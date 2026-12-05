"""全候选库评价，按查询分块控制内存；从不把 batch 内准确率作 Recall。"""
from time import perf_counter
import numpy as np
from threadpoolctl import threadpool_limits


def retrieval_report(query: np.ndarray, candidates: np.ndarray, ids: list[str], batch_size: int = 128) -> dict:
    if query.shape != candidates.shape or len(ids) != len(query) or len(set(ids)) != len(ids):
        raise ValueError("正式配对评价要求唯一 ID 与完整图文候选库对齐")
    if not len(ids) or not np.isfinite(query).all() or not np.isfinite(candidates).all():
        raise ValueError("评价特征不能为空且必须有限")
    ranks, cases = [], []
    start = perf_counter()
    with threadpool_limits(limits=4):
        for offset in range(0, len(query), batch_size):
            scores = query[offset:offset+batch_size] @ candidates.T
            order = np.argsort(-scores, axis=1, kind="stable")
            for j, positions in enumerate(order):
                correct = offset + j
                rank = int(np.flatnonzero(positions == correct)[0]) + 1
                ranks.append(rank)
                if rank > 1:
                    cases.append({"query_id": ids[correct], "paired_rank": rank,
                        "paired_score": float(scores[j, correct]),
                        "top_ids": [ids[int(i)] for i in positions[:10]],
                        "top_scores": [float(scores[j, i]) for i in positions[:10]]})
        seconds = perf_counter() - start
        single = []
        # 单查询延迟测量，包含向量打分与完整排序，不包含编码/投影和磁盘载入。
        for i in np.linspace(0, len(query)-1, min(50, len(query)), dtype=int):
            t0 = perf_counter()
            np.argsort(-(candidates @ query[i]), kind="stable")
            single.append((perf_counter() - t0) * 1000)
    ranks = np.asarray(ranks)
    return {**{f"recall@{k}": float(np.mean(ranks <= k)) for k in [1,5,10]},
        "mrr": float(np.mean(1/ranks)), "median_rank": float(np.median(ranks)),
        "queries": len(query), "candidates": len(candidates), "query_batch_size": batch_size,
        "total_seconds": seconds, "amortized_ms": seconds/len(query)*1000,
        "single_query_latency_ms": {"samples": len(single), "p50": float(np.median(single)), "p95": float(np.percentile(single,95)),
                                     "scope": "CPU precomputed-vector scoring and full sorting, excludes encoding/projection"},
        "ranks": ranks.tolist(), "failures": cases}


def evaluate_pair(text: np.ndarray, image: np.ndarray, ids: list[str]) -> dict:
    return {"text_to_image": retrieval_report(text,image,ids), "image_to_text": retrieval_report(image,text,ids)}


def compact(report: dict) -> dict:
    return {direction: {k:v for k,v in values.items() if k not in ["ranks","failures"]}
            for direction, values in report.items()}
