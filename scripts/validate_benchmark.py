"""训练前检查：等待下载、审计全部选中图像、评价 Frozen Validation。"""
import argparse
import logging
import time
import json
from meddeep.config import configure_runtime,load_config
configure_runtime()
from meddeep.data.audit import audit_benchmark
from meddeep.evaluation.experiment import evaluate_experiment

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--config",default="configs/phase2.yaml")
    parser.add_argument("--wait",action="store_true")
    args=parser.parse_args(); cfg=load_config(args.config)
    logging.basicConfig(level=logging.INFO,format="%(asctime)s %(message)s")
    required=[cfg["paths"]["data"] / s / "manifest.jsonl" for s in ["train","validation","test"]]
    required.append(cfg["paths"]["features"] / "validation/features.npz")
    deadline=time.monotonic()+7200
    while args.wait and not all(p.exists() for p in required) and time.monotonic()<deadline:
        logging.info("训练前准入：等待完整数据下载与验证特征，尚未训练")
        time.sleep(20)
    audit=audit_benchmark(cfg)
    logging.info("精确跨划分审计通过；近图注候选 %s，近图像候选 %s",len(audit["near_caption_candidates"]),len(audit["near_image_candidates"]))
    report=evaluate_experiment(cfg,"validation")
    print(json.dumps({k:v for k,v in report.items() if k!="details"},indent=2))
