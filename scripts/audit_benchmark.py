import argparse
import json
from meddeep.config import load_config
from meddeep.data.audit import audit_benchmark

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--config", default="configs/phase2.yaml")
    cfg = load_config(p.parse_args().config)
    report = audit_benchmark(cfg)
    print(json.dumps({key: value for key,value in report.items() if key not in ["near_image_candidates","near_caption_candidates"]}, indent=2))
