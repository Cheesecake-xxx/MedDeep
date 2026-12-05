"""仅在训练前按泄漏审计结果替换 Train/Validation，Test 内容与顺序不动。"""
import json
import logging
from pathlib import Path
import shutil
import numpy as np
from meddeep.config import load_config,ROOT
from meddeep.data.benchmark import source_metadata,caption_key,prepare_benchmark
from meddeep.storage import atomic_json,write_manifest,read_manifest

if __name__=="__main__":
    cfg=load_config("configs/phase2.yaml")
    if list((ROOT / "checkpoints/phase2").glob("*/last.pt")):
        raise RuntimeError("训练已经开始，禁止修改基准")
    root=cfg["paths"]["data"]; output=cfg["paths"]["outputs"]
    audit=json.loads((output / "data_audit.json").read_text(encoding="utf-8"))
    saved=json.loads((root / "selection.json").read_text(encoding="utf-8"))
    selected=saved["records"]
    by_id={row["id"]:row for values in selected.values() for row in values}
    exclusions=[]
    for item in audit["near_caption_candidates"]+audit.get("near_image_visual_matches",[]):
        a,b=by_id[item["left"]],by_id[item["right"]]
        target=a if a["split"]=="train" else b if b["split"]=="train" else a if a["split"]=="validation" else b
        exclusions.append({"id":target["id"],"split":target["split"],"reason":"pretraining near-duplicate audit", "pair":item})
    if not exclusions:
        print("No near-duplicate replacements required")
        raise SystemExit(0)
    iteration=len(saved.get("refinements",[]))+1
    forbidden={item["id"] for item in exclusions}
    forbidden.update(item["id"] for group in saved.get("refinements",[]) for item in group["excluded"])
    metadata=source_metadata(cfg)
    replaced=[]
    for split in ["validation","train"]:
        positions=[i for i,r in enumerate(selected[split]) if r["id"] in forbidden]
        if not positions:
            continue
        protected=[r for s in (["test"] if split=="validation" else ["validation","test"]) for r in metadata[s]]
        papers={r["source_paper_id"] for r in protected if r["source_paper_id"]}
        captions={caption_key(r["caption"]) for r in protected}
        existing={r["id"] for r in selected[split]}
        captions.update(caption_key(r["caption"]) for r in selected[split])
        pool=[]
        for row in metadata[split]:
            key=caption_key(row["caption"])
            if row["id"] in forbidden or row["id"] in existing or row["source_paper_id"] in papers or key in captions:
                continue
            pool.append(row); captions.add(key)
        indices=np.random.default_rng(cfg["seed"]+100*iteration+(split=="train")).choice(len(pool),len(positions),replace=False)
        snapshot=root / split / f"manifest_before_refinement_{iteration}.jsonl"
        shutil.copyfile(root / split / "manifest.jsonl",snapshot)
        for position,index in zip(positions,indices):
            old=selected[split][position]["id"]
            selected[split][position]=pool[int(index)]
            replaced.append({"split":split,"old":old,"new":selected[split][position]["id"]})
        saved["report"][split]["ids"]=[r["id"] for r in selected[split]]
    saved.setdefault("refinements",[]).append({"iteration":iteration,"excluded":exclusions,"replaced":replaced,
        "rule":"near captions or strict perceptual match; no test scores used", "seed_base":cfg["seed"]+100*iteration})
    shutil.copyfile(root / "selection.json",root / f"selection_before_refinement_{iteration}.json")
    shutil.copyfile(output / "data_audit.json",output / f"data_audit_before_refinement_{iteration}.json")
    if (output / "baseline_validation.json").exists():
        shutil.copyfile(output / "baseline_validation.json",output / f"baseline_validation_before_refinement_{iteration}.json")
    atomic_json(root / "selection.json",saved)
    logging.basicConfig(level=logging.INFO,format="%(asctime)s %(message)s")
    prepare_benchmark(cfg,["train","validation"])
    print(json.dumps(replaced,indent=2))
