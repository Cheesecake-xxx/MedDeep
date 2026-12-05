import argparse
from collections import defaultdict
from difflib import SequenceMatcher
import re
from meddeep.config import load_config
from meddeep.storage import atomic_json, read_manifest


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/smoke.yaml")
    args = parser.parse_args()
    cfg = load_config(args.config)
    records = []
    for split in ["train", "validation", "test"]:
        path = cfg["paths"]["data"] / split / "manifest.jsonl"
        if path.exists():
            records.extend(read_manifest(path))
    if not records:
        raise ValueError("无真实样本可审计")
    groups = defaultdict(list)
    for row in records:
        groups[row["image_sha256"]].append({"id": row["id"], "split": row["split"]})
    duplicate_images = [group for group in groups.values() if len(group) > 1]
    near_captions = []
    captions = [re.sub(r"\W+", " ", row["caption"].lower()).strip() for row in records]
    # smoke 数据量小，逐对审计；后续大规模采用候选召回避免二次复杂度。
    if len(records) > 1000:
        raise ValueError("逐对图注审计限 1000 对；大规模请先实现候选去重")
    for i, left in enumerate(records):
        for j in range(i + 1, len(records)):
            ratio = SequenceMatcher(None, captions[i], captions[j], autojunk=False).ratio()
            if ratio >= 0.90:
                near_captions.append({"left": left["id"], "right": records[j]["id"],
                                      "cross_split": left["split"] != records[j]["split"], "ratio": ratio})
    report = {"samples": len(records), "splits": sorted({row["split"] for row in records}),
              "duplicate_canonical_images": duplicate_images, "near_captions_threshold": 0.90,
              "near_captions": near_captions,
              "missing_source_paper_ids": sum(row["source_paper_id"] is None for row in records),
              "limitations": "SHA256 detects exact RGB PNG duplicates only; no perceptual near-image audit yet. "
                             "Paper-level and PMC pretraining overlap cannot be ruled out without source mapping."}
    atomic_json(cfg["paths"]["outputs"] / "data_audit.json", report)
    print(report)


if __name__ == "__main__":
    main()
