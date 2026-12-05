import argparse
import json
from pathlib import Path
from meddeep.config import configure_runtime,load_config
configure_runtime()
from meddeep.evaluation.experiment import evaluate_experiment,freeze_protocol

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--config",default="configs/phase2.yaml")
    p.add_argument("--split",choices=["validation","test"],default="validation")
    p.add_argument("--variant",choices=["frozen","infonce","hard"],default="frozen")
    p.add_argument("--checkpoint")
    p.add_argument("--freeze-protocol",action="store_true")
    a=p.parse_args(); cfg=load_config(a.config)
    if a.freeze_protocol:
        print(json.dumps(freeze_protocol(cfg),indent=2))
    else:
        checkpoint=Path(a.checkpoint) if a.checkpoint else cfg["paths"]["model"].parent / "phase2" / a.variant / "best.pt"
        report=evaluate_experiment(cfg,a.split,a.variant,checkpoint if a.variant!="frozen" else None)
        print(json.dumps({k:v for k,v in report.items() if k!="details"},indent=2))
