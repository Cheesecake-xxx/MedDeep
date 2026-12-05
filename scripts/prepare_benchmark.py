import argparse
import logging
from meddeep.config import load_config, configure_runtime
configure_runtime()
from meddeep.data.benchmark import prepare_benchmark

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/phase2.yaml")
    parser.add_argument("--splits", nargs="+", choices=["train", "validation", "test"])
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    prepare_benchmark(load_config(args.config), args.splits)
