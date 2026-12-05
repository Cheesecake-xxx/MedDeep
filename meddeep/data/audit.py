"""基准准入检查：ID、像素哈希、图注、论文，不依据测试分数筛数据。"""
from collections import defaultdict
from itertools import combinations
from difflib import SequenceMatcher
from pathlib import Path
from PIL import Image
import numpy as np
from meddeep.data.benchmark import caption_key
from meddeep.storage import atomic_json, digest, file_sha256, read_manifest


def audit_benchmark(cfg: dict) -> dict:
    root = cfg["paths"]["data"]
    data = {split: read_manifest(root / split / "manifest.jsonl") for split in ["train", "validation", "test"]}
    expected = cfg["dataset"]["sizes"]
    for split, rows in data.items():
        if len(rows) != expected[split] or any(row["split"] != split for row in rows):
            raise ValueError("划分数量或来源标记不匹配")
        for row in rows:
            if not row["caption"].strip() or not isinstance(row["concepts"], list):
                raise ValueError("字段或图文配对不完整")
            if file_sha256(root / row["image_path"]) != row["image_sha256"]:
                raise ValueError(f"图像 SHA 不匹配：{row['id']}")
    report = {"counts": {s: len(rows) for s, rows in data.items()},
              "manifest_digests": {s: digest(rows) for s, rows in data.items()},
              "cross_split": {}, "near_caption_candidates": [], "near_image_candidates": [],
              "near_image_visual_matches": []}
    for left, right in combinations(data, 2):
        collisions = {}
        for field in ["id", "source_paper_id", "image_sha256"]:
            a = {r[field] for r in data[left] if r[field]}
            b = {r[field] for r in data[right] if r[field]}
            collisions[field] = sorted(a & b)
        a = {caption_key(r["caption"]) for r in data[left]}
        b = {caption_key(r["caption"]) for r in data[right]}
        collisions["normalized_caption"] = sorted(a & b)
        report["cross_split"][f"{left}:{right}"] = collisions
    # 相近图注候选：字符 3-gram TF-IDF 检索前两近邻，再用字符序列比校验。
    # 不将候选自动删掉，也不把无候选解释为没有所有形式的近重复。
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.neighbors import NearestNeighbors
    from sklearn import set_config
    set_config(working_memory=128)
    rows = [r for values in data.values() for r in values]
    texts = [caption_key(r["caption"]) for r in rows]
    matrix = TfidfVectorizer(analyzer="char", ngram_range=(3, 3), min_df=2, max_features=40000).fit_transform(texts)
    neighbors = NearestNeighbors(n_neighbors=3, metric="cosine", n_jobs=2).fit(matrix)
    distances, positions = neighbors.kneighbors(matrix)
    seen = set()
    for i, nearest in enumerate(positions):
        for j, distance in zip(nearest, distances[i]):
            j = int(j)
            if i == j or rows[i]["split"] == rows[j]["split"] or tuple(sorted((i, j))) in seen:
                continue
            seen.add(tuple(sorted((i, j))))
            if distance <= 0.15 and SequenceMatcher(None, texts[i], texts[j], autojunk=False).ratio() >= 0.9:
                report["near_caption_candidates"].append({"left": rows[i]["id"], "right": rows[j]["id"],
                                                          "cosine": float(1-distance)})
    hashes = defaultdict(list)
    for row in rows:
        hashes[row["average_hash"]].append(row)
    for group in hashes.values():
        if len(group) > 1 and len({r["split"] for r in group}) > 1:
            report["near_image_candidates"].append([r["id"] for r in group])
            thumbnails={}
            aspects={}
            for row in group:
                with Image.open(root / row["image_path"]) as image:
                    aspects[row["id"]]=image.width/image.height
                    thumbnails[row["id"]]=np.asarray(image.convert("L").resize((64,64)),dtype=float)
            for a,b in combinations(group,2):
                if a["split"]==b["split"]:
                    continue
                x,y=thumbnails[a["id"]],thumbnails[b["id"]]
                difference=np.abs(x-y)
                if min(x.std(),y.std())>=5 and abs(aspects[a["id"]]/aspects[b["id"]]-1)<=0.02 and difference.mean()<=1 and np.percentile(difference,95)<=3:
                    report["near_image_visual_matches"].append({"left":a["id"],"right":b["id"],"mean_absolute_gray_difference":float(difference.mean())})
    report["missing_pmcid"] = {s: sum(not r["source_paper_id"] for r in values) for s, values in data.items()}
    report["missing_concepts"] = {s: sum(not r["concepts"] for r in values) for s, values in data.items()}
    report["passed_exact_leakage_gate"] = not any(values for pair in report["cross_split"].values() for values in pair.values())
    report["passed_training_gate"] = report["passed_exact_leakage_gate"] and not report["near_caption_candidates"] and not report["near_image_visual_matches"]
    report["near_image_rule"]="same 8x8 average hash + 64x64 grayscale MAE<=1, P95 difference<=3, aspect difference<=2%, non-flat images"
    report["limitations"] = ["average hash exact matches are candidates, not proof of duplicate images",
        "near captions use only top-2 non-self candidates; not exhaustive semantic equivalence",
        "PMC-15M pretraining overlap cannot be ruled out; benchmark-internal evaluation"]
    atomic_json(cfg["paths"]["outputs"] / "data_audit.json", report)
    if not report["passed_exact_leakage_gate"]:
        raise ValueError("跨划分存在精确重复；训练准入检查失败，需在训练前处理并重新冻结数据")
    if not report["passed_training_gate"]:
        raise ValueError("存在近重复图注或高相似图像候选，需在训练前保守排除并重新审计")
    return report
