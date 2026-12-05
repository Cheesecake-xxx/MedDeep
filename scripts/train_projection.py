import argparse
import json
import logging
from meddeep.config import configure_runtime, load_config
configure_runtime()
from meddeep.training.engine import train_projection

if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--config",default="configs/phase2.yaml")
    p.add_argument("--variant",choices=["infonce","hard"],required=True)
    p.add_argument("--resume",action="store_true")
    a=p.parse_args()
    logging.basicConfig(level=logging.INFO,format="%(asctime)s %(message)s")
    print(json.dumps(train_projection(load_config(a.config),a.variant,a.resume),indent=2,default=str))
