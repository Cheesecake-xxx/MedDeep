"""逐 split 复用现有特征缓存；可等待并行下载落盘，不参与训练。"""
import argparse
import logging
import time
from meddeep.config import configure_runtime,load_config
configure_runtime()
from meddeep.features import extract_features
from meddeep.storage import atomic_json

if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--config",default="configs/phase2.yaml")
    parser.add_argument("--wait",action="store_true")
    parser.add_argument("--splits",nargs="+",default=["train","validation","test"])
    args=parser.parse_args()
    cfg=load_config(args.config)
    logging.basicConfig(level=logging.INFO,format="%(asctime)s %(message)s")
    for split in args.splits:
        cfg["dataset"]["split"]=split
        manifest=cfg["paths"]["data"] / split / "manifest.jsonl"
        deadline=time.monotonic()+7200
        while args.wait and not manifest.exists() and time.monotonic()<deadline:
            logging.info("等待 %s 完整 manifest；未开始训练",split)
            time.sleep(15)
        report=extract_features(cfg)
        atomic_json(cfg["paths"]["outputs"] / f"frozen_{split}_build.json",report)
