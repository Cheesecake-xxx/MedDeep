import json
from pathlib import Path
import numpy as np
from meddeep.config import ROOT
from meddeep.storage import read_manifest,atomic_json

if __name__=="__main__":
    directory=ROOT / "outputs/phase2"
    records=read_manifest(ROOT / "data/phase2/test/manifest.jsonl")
    original=json.loads((directory / "frozen_test.json").read_text(encoding="utf-8"))
    findings=[]
    for variant in ["infonce","hard"]:
        trained=json.loads((directory / f"{variant}_test.json").read_text(encoding="utf-8"))
        for direction in ["text_to_image","image_to_text"]:
            before=np.asarray(original["details"][direction]["ranks"])
            after=np.asarray(trained["details"][direction]["ranks"])
            groups={"improved_rank":np.flatnonzero(after<before),"worse_rank":np.flatnonzero(after>before),
                    "unchanged_failure":np.flatnonzero((after==before)&(after>1))}
            for category,positions in groups.items():
                examples=[{"query_id":records[int(i)]["id"],"caption":records[int(i)]["caption"],
                           "paper_url":records[int(i)]["paper_url"],"frozen_rank":int(before[i]),
                           "trained_rank":int(after[i])} for i in positions[:3]]
                findings.append({"variant":variant,"direction":direction,"category":category,
                                 "count":len(positions),"selection":"first 3 in fixed official Test ID order","examples":examples})
    atomic_json(directory / "error_analysis.json",findings)
    print(json.dumps([{k:v for k,v in item.items() if k!="examples"} for item in findings],ensure_ascii=False,indent=2))
