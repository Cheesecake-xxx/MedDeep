import argparse
import logging
import json
import time
from meddeep.config import configure_runtime, load_config
configure_runtime()
from meddeep.features import extract_features
from meddeep.storage import atomic_json


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/smoke.yaml")
    parser.add_argument("--split", choices=["train", "validation", "test"])
    args = parser.parse_args()
    cfg = load_config(args.config)
    if args.split:
        cfg["dataset"]["split"] = args.split
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    report = extract_features(cfg)
    atomic_json(cfg["paths"]["outputs"] / f"build_{cfg['dataset']['split']}_{time.time_ns()}.json", report)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
