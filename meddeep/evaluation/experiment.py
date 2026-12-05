import json
from pathlib import Path
from time import perf_counter
import torch
import numpy as np
from meddeep.evaluation.retrieval import evaluate_pair,compact
from meddeep.training.engine import load_split,load_projection,project_numpy,resolve_device
from meddeep.storage import atomic_json,atomic_npz,digest,file_sha256
from meddeep.features import validate_features


def evaluate_experiment(cfg: dict, split: str, variant: str = "frozen", checkpoint: Path | None = None) -> dict:
    if split not in {"validation","test"}:
        raise ValueError("正式评价仅支持 validation/test")
    output = cfg["paths"]["outputs"]
    audit = json.loads((output / "data_audit.json").read_text(encoding="utf-8"))
    if not audit.get("passed_training_gate",False):
        raise ValueError("数据审计未通过")
    rows,image,text,signature = load_split(cfg,split)
    if digest(rows) != audit["manifest_digests"][split]:
        raise ValueError("审计后评价库发生变化")
    if split == "test":
        protocol = json.loads((output / "final_protocol.json").read_text(encoding="utf-8"))
        if protocol["config_digest"] != digest(json.loads(json.dumps(cfg,default=str))):
            raise ValueError("最终评价协议已锁定；不能修改超参数后重用该测试协议")
        if variant == "frozen":
            if protocol["frozen_signature"] != signature:
                raise ValueError("最终冻结基线签名变化")
        elif file_sha256(checkpoint) != protocol["models"][variant]["sha256"]:
            raise ValueError("测试模型与提前锁定的 checkpoint 不同")
    projection_seconds=0.
    if variant != "frozen":
        device=resolve_device(cfg["training"]["device"])
        model,state=load_projection(checkpoint,device)
        if state["contract"]["frozen_signature"] != signature or state["contract"]["variant"] != variant:
            raise ValueError("模型/特征/实验类型不匹配")
        start=perf_counter()
        key=digest({"manifest":digest(rows),"source":signature,"checkpoint":file_sha256(checkpoint)})
        cache=cfg["paths"]["features"].parent / "trained" / variant / split / f"{key}.npz"
        if cache.exists():
            with np.load(cache,allow_pickle=False) as item:
                if list(item["ids"]) != [r["id"] for r in rows] or str(item["key"]) != key:
                    raise ValueError("正式投影缓存错位")
                text,image=item["text"].copy(),item["image"].copy()
                validate_features(text,len(rows)); validate_features(image,len(rows))
        else:
            text,image=project_numpy(model,text,image,device)
            atomic_npz(cache,ids=np.array([r["id"] for r in rows]),key=np.array(key),text=text,image=image)
        if device.type=="cuda":
            torch.cuda.synchronize()
        projection_seconds=perf_counter()-start
    metrics=evaluate_pair(text,image,[r["id"] for r in rows])
    report={"variant":variant,"split":split,"count":len(rows),"manifest_digest":digest(rows),
        "model_signature":signature,"checkpoint_sha256":file_sha256(checkpoint) if checkpoint else None,
        "projection_seconds":projection_seconds,"metrics":compact(metrics),"details":metrics,
        "protocol":"all queries search the entire corresponding split candidate library; unique original pairing; stable ties",
        "limitations":["paired relevance is incomplete medical relevance","PMC pretraining overlap cannot be excluded"]}
    name="baseline_validation" if variant=="frozen" and split=="validation" else f"{variant}_{split}"
    atomic_json(output / f"{name}.json",report)
    return report


def freeze_protocol(cfg: dict) -> dict:
    output=cfg["paths"]["outputs"]
    if (output / "final_protocol.json").exists():
        raise FileExistsError("测试协议已锁定，不得覆盖；使用已有协议进行评价")
    frozen=json.loads((output / "baseline_validation.json").read_text(encoding="utf-8"))
    models={}
    for variant in ["infonce","hard"]:
        summary=json.loads((output / variant / "summary.json").read_text(encoding="utf-8"))
        validation=json.loads((output / f"{variant}_validation.json").read_text(encoding="utf-8"))
        path=Path(summary["checkpoint"])
        sha=file_sha256(path)
        if validation["checkpoint_sha256"] != sha:
            raise ValueError("最佳 checkpoint 与 validation 报告不一致")
        models[variant]={"path":str(path),"sha256":sha,"validation":validation["metrics"],
                        "epochs":summary["trained_epochs"],"best_epoch":summary["best_epoch"]}
    chosen=max(models,key=lambda variant:(sum(x["recall@1"] for x in models[variant]["validation"].values()),
                                          sum(x["mrr"] for x in models[variant]["validation"].values())))
    protocol={"config_digest":digest(json.loads(json.dumps(cfg,default=str))),
        "frozen_signature":frozen["model_signature"],"models":models,"selected_variant":chosen,
        "selection_rule":"best epoch by mean bidirectional full-validation R@1, then MRR; UI variant selected by same rule",
        "test_used_for_selection":False,"seed":cfg["seed"],"test_size":cfg["dataset"]["sizes"]["test"]}
    atomic_json(output / "final_protocol.json",protocol)
    from meddeep.config import ROOT
    atomic_json(output / "model_registry.json",{"selected_variant":chosen,
        "checkpoint":str(Path(models[chosen]["path"]).relative_to(ROOT)),"sha256":models[chosen]["sha256"],
        "selection_rule":protocol["selection_rule"],"test_used_for_selection":False})
    return protocol
