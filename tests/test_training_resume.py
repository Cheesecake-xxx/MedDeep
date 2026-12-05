"""合成特征仅验证训练恢复状态，不作为任何实际性能结果。"""
import copy
import numpy as np
import pytest
import torch
import meddeep.training.engine as engine
from meddeep.storage import atomic_json,digest


def test_resume_restores_optimizer_scheduler_shuffle_and_dropout_rng(tmp_path,monkeypatch):
    rng=np.random.default_rng(11)
    arrays=rng.normal(size=(8,512)).astype("float32")
    arrays/=np.linalg.norm(arrays,axis=1,keepdims=True)
    records={s:[{"id":f"{s}_{i}","split":s,"caption":str(i),"image_sha256":str(i),
                  "source_paper_id":str(i),"concepts":[]} for i in range(8)] for s in ["train","validation"]}
    monkeypatch.setattr(engine,"load_split",lambda cfg,s:(records[s],arrays,arrays,"fixture"))

    def config(directory):
        cfg={"seed":42,"model":{"cpu_threads":2},
             "paths":{"model":directory / "models" / "biomedclip","outputs":directory / "outputs"},
             "training":{"hidden_dim":8,"dropout":0.2,"temperature":0.05,"learn_temperature":True,
                "batch_size":4,"lr":0.001,"weight_decay":0.01,"max_epochs":3,"patience":10,
                "semantic_positive_threshold":0.9,"hard_k":2,"hard_weight":0.2,"device":"cpu"}}
        atomic_json(cfg["paths"]["model"] / "provenance.json",{"fixture":True})
        atomic_json(cfg["paths"]["outputs"] / "data_audit.json",{"passed_exact_leakage_gate":True,"passed_training_gate":True,
            "manifest_digests":{s:digest(rows) for s,rows in records.items()}})
        atomic_json(cfg["paths"]["outputs"] / "baseline_validation.json",{"split":"validation",
            "manifest_digest":digest(records["validation"]),"model_signature":"fixture"})
        return cfg

    full=config(tmp_path / "full")
    engine.train_projection(full,"infonce")
    interrupted=config(tmp_path / "resume")
    save=engine.atomic_checkpoint
    def fail_on_second_epoch(path,state):
        if path.name=="last.pt" and state["epoch"]==2:
            raise RuntimeError("simulate power loss")
        save(path,state)
    monkeypatch.setattr(engine,"atomic_checkpoint",fail_on_second_epoch)
    with pytest.raises(RuntimeError,match="power loss"):
        engine.train_projection(interrupted,"infonce")
    monkeypatch.setattr(engine,"atomic_checkpoint",save)
    report=engine.train_projection(interrupted,"infonce",resume=True)
    assert report["trained_epochs"]==3
    a=torch.load(full["paths"]["model"].parent / "phase2/infonce/last.pt",weights_only=True)
    b=torch.load(interrupted["paths"]["model"].parent / "phase2/infonce/last.pt",weights_only=True)
    assert all(torch.equal(a["model"][key],b["model"][key]) for key in a["model"])
    assert [row["train_loss"] for row in a["history"]]==[row["train_loss"] for row in b["history"]]
    assert a["scheduler"]==b["scheduler"]
    changed=copy.deepcopy(interrupted)
    changed["training"]["lr"]*=2
    with pytest.raises(ValueError,match="恢复"):
        engine.train_projection(changed,"infonce",resume=True)
