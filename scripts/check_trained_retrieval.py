"""已训练模型的实际 CPU/GPU 检索验收，不创建替代数据或分数。"""
import argparse
import json
from pathlib import Path
import numpy as np
from meddeep.config import configure_runtime,load_config,ROOT
configure_runtime()
from meddeep.retrieval.service import RetrievalService
from meddeep.storage import atomic_json

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--config",default="configs/smoke.yaml")
    p.add_argument("--split",choices=["train","validation","test"])
    p.add_argument("--device",choices=["cpu","cuda"],default="cpu")
    a=p.parse_args(); cfg=load_config(a.config)
    if a.split:
        cfg["dataset"]["split"]=a.split
    cfg["model"]["device"]=a.device
    registry=json.loads((ROOT / "outputs/phase2/model_registry.json").read_text(encoding="utf-8"))
    checkpoint=ROOT / registry["checkpoint"]
    original=RetrievalService(cfg)
    trained=RetrievalService(cfg,checkpoint)
    query=original.records[0]
    reports={}
    for label,service in [("original",original),("trained",trained)]:
        if label=="trained":
            service.encoder=original.encoder
        results={mode:service.search(mode,query["caption"],query["id"],5,0.5)
                 for mode in ["text_to_image","image_to_text","image_to_image","image_text_to_image"]}
        for mode,result in results.items():
            assert len(result["results"])==5
            assert all(np.isfinite(r["score"]) and r["id"] in service.id_to_position for r in result["results"])
            if mode in {"image_to_image","image_text_to_image"}:
                assert query["id"] not in {r["id"] for r in result["results"]}
        warm=[service.search("text_to_image",query["caption"],k=5)["seconds"] for _ in range(5)]
        reports[label]={"cases":results,"warm_text_search_seconds":warm}
    report={"device":a.device,"encoder_device":str(original.encoder.device),
            "projection_device":str(trained.projection_device),"count":len(original.records),
            "checkpoint_sha256":trained.checkpoint_sha,"variant":registry["selected_variant"],"results":reports}
    atomic_json(ROOT / f"outputs/phase2/retrieval_{a.device}_{cfg['dataset']['split']}_{len(original.records)}_check.json",report)
    print(json.dumps({k:v for k,v in report.items() if k!="results"},indent=2))
