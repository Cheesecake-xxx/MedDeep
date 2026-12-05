import argparse
import logging
from meddeep.config import configure_runtime, load_config
configure_runtime()
from meddeep.data.roco import prepare_data


def main():
    parser = argparse.ArgumentParser(description="小规模真实 ROCOv2 下载，默认 streaming")
    parser.add_argument("--config", default="configs/smoke.yaml")
    parser.add_argument("--method", choices=["streaming", "viewer"])
    parser.add_argument("--split", choices=["train", "validation", "test"])
    parser.add_argument("--count", type=int)
    args = parser.parse_args()
    cfg = load_config(args.config)
    if args.split:
        cfg["dataset"]["split"] = args.split
    if args.count is not None:
        if not 1 <= args.count <= 10000:
            parser.error("count 必须为 1–10000")
        cfg["dataset"]["count"] = args.count
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    print(prepare_data(cfg, args.method))


if __name__ == "__main__":
    main()
