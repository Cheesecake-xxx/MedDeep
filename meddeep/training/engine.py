"""PyTorch 自主训练循环：仅缓存特征参与计算图；全库 validation 选模。"""
import copy
import json
import logging
import os
from pathlib import Path
import random
from time import perf_counter
import numpy as np
import torch
from meddeep.features import load_bundle
from meddeep.models.projection import DualResidualProjection
from meddeep.losses.contrastive import symmetric_infonce, explicit_negative_loss
from meddeep.evaluation.retrieval import evaluate_pair, compact
from meddeep.storage import atomic_json, atomic_npz, digest, file_sha256
from meddeep.training.mining import negative_mask, mine_hard_negatives

LOGGER = logging.getLogger(__name__)


def load_split(cfg: dict, split: str):
    config = copy.deepcopy(cfg)
    config["dataset"]["split"] = split
    return load_bundle(config)


def resolve_device(requested: str) -> torch.device:
    device = "cuda" if requested == "auto" and torch.cuda.is_available() else ("cpu" if requested == "auto" else requested)
    if device not in {"cpu", "cuda"} or device == "cuda" and not torch.cuda.is_available():
        raise ValueError(f"设备不可用：{device}")
    return torch.device(device)


def new_model(settings: dict) -> DualResidualProjection:
    arguments={key:settings[key] for key in ["hidden_dim","dropout","temperature","learn_temperature"]}
    arguments.update({key:settings[key] for key in ["text_hidden_dim","image_hidden_dim","text_dropout","image_dropout"] if key in settings})
    return DualResidualProjection(**arguments)


def atomic_checkpoint(path: Path, state: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".pt.tmp")
    torch.save(state, temporary)
    os.replace(temporary,path)


def project_numpy(model, text: np.ndarray, image: np.ndarray, device: torch.device) -> tuple[np.ndarray,np.ndarray]:
    model.eval()
    outputs_t, outputs_i = [], []
    with torch.inference_mode():
        for offset in range(0,len(text),512):
            t,i = model(torch.as_tensor(text[offset:offset+512],device=device),torch.as_tensor(image[offset:offset+512],device=device))
            outputs_t.append(t.cpu().numpy()); outputs_i.append(i.cpu().numpy())
    return np.concatenate(outputs_t), np.concatenate(outputs_i)


def load_projection(path: Path, device: str | torch.device = "cpu"):
    state = torch.load(path,map_location=device,weights_only=True)
    if state.get("format") != "meddeep-projection-v1":
        raise ValueError("不支持的投影 checkpoint 格式")
    model = new_model(state["settings"]).to(device)
    model.load_state_dict(state["model"])
    model.eval()
    return model,state


def train_projection(cfg: dict, variant: str, resume: bool = False) -> dict:
    if variant not in {"infonce","hard"}:
        raise ValueError("variant 必须为 infonce/hard")
    output = cfg["paths"]["outputs"]
    audit = json.loads((output / "data_audit.json").read_text(encoding="utf-8"))
    baseline = json.loads((output / "baseline_validation.json").read_text(encoding="utf-8"))
    if not audit.get("passed_training_gate",False) or baseline["split"] != "validation":
        raise ValueError("先通过正式数据审计与冻结 Validation 基准，才能训练")
    rows,image,text,signature = load_split(cfg,"train")
    val_rows,val_image,val_text,val_signature = load_split(cfg,"validation")
    if signature != val_signature or any(r["split"] != "train" for r in rows) or any(r["split"] != "validation" for r in val_rows):
        raise ValueError("训练/验证来源或冻结模型未对齐")
    if digest(rows) != audit["manifest_digests"]["train"] or digest(val_rows) != audit["manifest_digests"]["validation"]:
        raise ValueError("审计后数据发生变化，拒绝训练")
    if baseline["manifest_digest"] != digest(val_rows) or baseline["model_signature"] != signature:
        raise ValueError("验证基准与当前特征不一致")
    settings = cfg["training"]
    seed = cfg["seed"]
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
    torch.set_num_threads(cfg["model"]["cpu_threads"])
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    torch.backends.cudnn.benchmark = False
    torch.use_deterministic_algorithms(True)
    device = resolve_device(settings["device"])
    if device.type == "cuda":
        torch.cuda.manual_seed_all(seed)
    generator = torch.Generator().manual_seed(seed)
    model = new_model(settings).to(device)
    parameters = [p for name,p in model.named_parameters() if name != "logit_scale"]
    groups = [{"params":parameters,"weight_decay":settings["weight_decay"]}]
    if model.logit_scale.requires_grad:
        groups.append({"params":[model.logit_scale],"weight_decay":0.0})
    optimizer = torch.optim.AdamW(groups,lr=settings["lr"])
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer,T_max=settings["max_epochs"])
    run_dir = output / variant
    run_dir.mkdir(parents=True,exist_ok=True)
    checkpoint_dir = cfg["paths"]["model"].parent / "phase2" / variant
    contract = {"train_manifest":digest(rows),"validation_manifest":digest(val_rows),
                "frozen_signature":signature,"settings":settings,"seed":seed,"variant":variant,
                "base_model_identity":digest(json.loads((cfg["paths"]["model"] / "provenance.json").read_text(encoding="utf-8")))}
    atomic_json(run_dir / "config.json",json.loads(json.dumps(cfg,default=str)))
    allowed,filter_report = negative_mask(rows,text,settings["semantic_positive_threshold"],settings.get("near_caption_threshold",0.9))
    atomic_json(run_dir / "negative_rules.json",filter_report)
    val_allowed,_ = negative_mask(val_rows,val_text,settings["semantic_positive_threshold"],settings.get("near_caption_threshold",0.9))
    mined = mine_hard_negatives(rows,text,image,allowed,settings["hard_k"],run_dir) if variant=="hard" else None
    allowed_tensor = torch.as_tensor(allowed,device=device)
    train_text = torch.as_tensor(text,device=device)
    train_image = torch.as_tensor(image,device=device)
    negatives = {direction:torch.as_tensor(mined[direction],device=device) for direction in ["t2i","i2t"]} if mined else {}
    history, best, bad_epochs, first_epoch = [], (-float("inf"),-float("inf")), 0, 1
    best_epoch = 0
    if resume:
        state = torch.load(checkpoint_dir / "last.pt",map_location=device,weights_only=True)
        if state["contract"] != contract:
            raise ValueError("恢复时数据、配置或模型签名不同，拒绝混合实验")
        model.load_state_dict(state["model"]); optimizer.load_state_dict(state["optimizer"])
        scheduler.load_state_dict(state["scheduler"])
        history,best,bad_epochs = state["history"],tuple(state["best"]),state["bad_epochs"]
        first_epoch,best_epoch = state["epoch"]+1,state["best_epoch"]
        torch.set_rng_state(state["torch_rng"].cpu())
        generator.set_state(state["shuffle_rng"].cpu())
        random.setstate(state["python_rng"])
        if device.type == "cuda":
            torch.cuda.set_rng_state_all([s.cpu() for s in state["cuda_rng"]])
    elif (checkpoint_dir / "last.pt").exists():
        raise FileExistsError("已有实验 checkpoint；使用 --resume 或新输出/模型目录，禁止静默覆盖")
    total_start = perf_counter()
    for epoch in range(first_epoch,settings["max_epochs"]+1):
        if bad_epochs >= settings["patience"]:
            break
        epoch_start = perf_counter()
        model.train()
        order = torch.randperm(len(rows),generator=generator).to(device)
        total_loss,total_base,total_hard,seen = 0.,0.,0.,0
        lr = optimizer.param_groups[0]["lr"]
        for offset in range(0,len(rows),settings["batch_size"]):
            indices = order[offset:offset+settings["batch_size"]]
            if len(indices)<2:
                continue
            t,i = model(train_text[indices],train_image[indices])
            base_loss = symmetric_infonce(t,i,model.scale(),allowed_tensor[indices][:,indices])
            hard_loss = torch.zeros((),device=device)
            if mined is not None:
                ti, it = negatives["t2i"][indices], negatives["i2t"][indices]
                valid_t = (ti>=0) & ~(ti[:,:,None] == indices[None,None,:]).any(-1)
                valid_i = (it>=0) & ~(it[:,:,None] == indices[None,None,:]).any(-1)
                neg_i = model.image_head(train_image[ti.clamp_min(0)].reshape(-1,512)).reshape(*ti.shape,512)
                neg_t = model.text_head(train_text[it.clamp_min(0)].reshape(-1,512)).reshape(*it.shape,512)
                hard_loss = (explicit_negative_loss(t,i,neg_i,model.scale(),valid_t)+
                             explicit_negative_loss(i,t,neg_t,model.scale(),valid_i))/2
            loss = base_loss + settings["hard_weight"]*hard_loss
            if not torch.isfinite(loss):
                raise FloatingPointError("训练出现非有限损失，停止并保留上个 checkpoint")
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(),1.0,error_if_nonfinite=True)
            optimizer.step()
            count = len(indices)
            total_loss+=loss.item()*count; total_base+=base_loss.item()*count; total_hard+=hard_loss.item()*count; seen+=count
        vt,vi = project_numpy(model,val_text,val_image,device)
        metrics = evaluate_pair(vt,vi,[r["id"] for r in val_rows])
        with torch.inference_mode():
            validation_loss = symmetric_infonce(torch.as_tensor(vt,device=device),torch.as_tensor(vi,device=device),
                model.scale(),torch.as_tensor(val_allowed,device=device)).item()
        score = (sum(v["recall@1"] for v in metrics.values())/2, sum(v["mrr"] for v in metrics.values())/2)
        improved = score > best
        if improved:
            best,bad_epochs,best_epoch = score,0,epoch
        else:
            bad_epochs+=1
        record = {"epoch":epoch,"train_loss":total_loss/seen,"train_infonce":total_base/seen,
            "train_hard_loss":total_hard/seen,"train_pairs_seen":seen,"validation_loss":validation_loss,
            "validation":compact(metrics),"lr":lr,"temperature":float(1/model.scale().item()),
            "seconds":perf_counter()-epoch_start,"best":improved}
        history.append(record)
        scheduler.step()
        state = {"format":"meddeep-projection-v1","model":model.state_dict(),"settings":settings,"contract":contract,
            "epoch":epoch,"optimizer":optimizer.state_dict(),"scheduler":scheduler.state_dict(),
            "history":history,"best":list(best),"best_epoch":best_epoch,"bad_epochs":bad_epochs,
            "torch_rng":torch.get_rng_state(),"shuffle_rng":generator.get_state(),"python_rng":random.getstate(),
            "cuda_rng":torch.cuda.get_rng_state_all() if device.type=="cuda" else []}
        atomic_checkpoint(checkpoint_dir / "last.pt",state)
        if improved:
            atomic_checkpoint(checkpoint_dir / "best.pt",state)
            atomic_json(run_dir / "best_validation.json",{"epoch":epoch,"metrics":metrics})
        atomic_json(run_dir / "history.json",history)
        LOGGER.info("%s epoch=%s loss=%.4f val_loss=%.4f full_val_R1=%.4f best=%s",variant,epoch,record["train_loss"],validation_loss,score[0],improved)
    report = {"variant":variant,"train_count":len(rows),"validation_count":len(val_rows),
        "trained_epochs":len(history),"best_epoch":best_epoch,"device":str(device),
        "gpu":torch.cuda.get_device_name(device) if device.type=="cuda" else None,
        "trainable_parameters":sum(p.numel() for p in model.parameters() if p.requires_grad),
        "seconds_this_invocation":perf_counter()-total_start,"total_epoch_seconds":sum(r["seconds"] for r in history),
        "checkpoint":str(checkpoint_dir / "best.pt"),"checkpoint_sha256":file_sha256(checkpoint_dir / "best.pt"),
        "stopped_early":len(history)<settings["max_epochs"],"contract":contract}
    atomic_json(run_dir / "summary.json",report)
    plot_history(history,run_dir / "training_curves.png")
    return report


def plot_history(history: list[dict], target: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    epochs = [r["epoch"] for r in history]
    figure,axes = plt.subplots(1,3,figsize=(14,4))
    axes[0].plot(epochs,[r["train_loss"] for r in history],label="Train (in-batch)")
    axes[0].plot(epochs,[r["validation_loss"] for r in history],label="Validation (full library)")
    axes[0].set_title("Actual contrastive loss"); axes[0].legend()
    for direction in ["text_to_image","image_to_text"]:
        axes[1].plot(epochs,[r["validation"][direction]["recall@1"] for r in history],label=direction)
    axes[1].set_title("Full validation Recall@1"); axes[1].legend()
    axes[2].plot(epochs,[r["lr"] for r in history]); axes[2].set_title("Learning rate")
    for axis in axes:
        axis.set_xlabel("Epoch"); axis.grid(alpha=0.2)
    figure.tight_layout(); figure.savefig(target,dpi=150); plt.close(figure)
