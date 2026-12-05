from collections import defaultdict
from difflib import SequenceMatcher
import numpy as np
from threadpoolctl import threadpool_limits
from meddeep.data.benchmark import caption_key
from meddeep.storage import atomic_json, atomic_npz, digest


def negative_mask(records: list[dict], texts: np.ndarray, threshold: float = 0.9,
                  caption_threshold: float = 0.9) -> tuple[np.ndarray, dict]:
    """True 为可用负例，False 为配对/疑似语义正例。CUI 仅作弱辅助信号。"""
    n = len(records)
    allowed = np.ones((n,n), dtype=bool)
    np.fill_diagonal(allowed, False)
    for field in ["image_sha256", "source_paper_id", "caption"]:
        groups = defaultdict(list)
        for i, row in enumerate(records):
            key = caption_key(row[field]) if field == "caption" else row.get(field)
            if key:
                groups[key].append(i)
        for positions in groups.values():
            if len(positions) > 1:
                allowed[np.ix_(positions, positions)] = False
    before = int((~allowed).sum()) - n
    captions = [caption_key(r["caption"]) for r in records]
    concepts = [set(r["concepts"]) for r in records]
    with threadpool_limits(limits=4):
        for offset in range(0,n,256):
            similarity = texts[offset:offset+256] @ texts.T
            for a,b in zip(*np.where(similarity >= threshold)):
                i,j = offset + int(a), int(b)
                if i >= j or not allowed[i,j]:
                    continue
                union = concepts[i] | concepts[j]
                overlap = len(concepts[i] & concepts[j]) / len(union) if union else 0
                if overlap >= 0.8 or SequenceMatcher(None, captions[i], captions[j], autojunk=False).ratio() >= caption_threshold:
                    allowed[i,j] = allowed[j,i] = False
    return allowed, {"paired_excluded": n, "source_or_exact_duplicate_directed_pairs": before,
                     "additional_suspected_positive_directed_pairs": int((~allowed).sum())-n-before,
                     "text_cosine_threshold": threshold,
                     "caption_sequence_threshold": caption_threshold,
                     "rule": "same ID/image SHA/normalized caption/PMCID; or high frozen-text cosine with CUI Jaccard>=0.8 or caption ratio>=0.9",
                     "limitation": "remaining negatives may still be medically relevant; CUI often describes modality only"}


def mine_hard_negatives(records: list[dict], text: np.ndarray, image: np.ndarray,
                        allowed: np.ndarray, k: int, output_dir=None) -> dict:
    if not records or any(row["split"] != "train" for row in records):
        raise ValueError("困难负样本只能来自 train")
    if text.shape != image.shape or len(text) != len(records) or allowed.shape != (len(text),len(text)):
        raise ValueError("挖掘输入未对齐")
    result = {}
    with threadpool_limits(limits=4):
        for direction, queries, candidates, mask in [("t2i", text, image, allowed), ("i2t", image, text, allowed.T)]:
            indices = np.full((len(text),k), -1, dtype=np.int64)
            scores_out = np.full((len(text),k), -np.inf, dtype=np.float32)
            for offset in range(0,len(text),256):
                scores = queries[offset:offset+256] @ candidates.T
                scores[~mask[offset:offset+256]] = -np.inf
                order = np.argsort(-scores,axis=1,kind="stable")[:,:k]
                values = np.take_along_axis(scores, order, axis=1)
                indices[offset:offset+len(order)] = np.where(np.isfinite(values),order,-1)
                scores_out[offset:offset+len(order)] = values
            result[direction] = indices
            result[direction + "_scores"] = scores_out
    if output_dir is not None:
        atomic_npz(output_dir / "hard_negatives.npz", **result)
        atomic_json(output_dir / "hard_negative_provenance.json", {
            "train_manifest_digest": digest(records), "split": "train", "k": k,
            "ids": [r["id"] for r in records], "source": "frozen BiomedCLIP train embeddings only",
            "examples": [{"query_id": records[i]["id"], "query_caption": records[i]["caption"],
                          "negative_id": records[int(j)]["id"], "negative_caption": records[int(j)]["caption"],
                          "cosine": float(result["t2i_scores"][i,slot])}
                         for i in range(min(20,len(records))) for slot,j in enumerate(result["t2i"][i]) if j >= 0]})
    return result
