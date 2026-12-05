import numpy as np


def paired_metrics(query_features: np.ndarray, candidate_features: np.ndarray) -> dict:
    """第 i 个 query 的唯一已知配对为第 i 个 candidate。"""
    if query_features.ndim != 2 or query_features.shape != candidate_features.shape or not len(query_features):
        raise ValueError("配对指标要求非空且一一对齐的同形特征")
    if not np.isfinite(query_features).all() or not np.isfinite(candidate_features).all():
        raise ValueError("评价特征必须有限")
    scores = query_features @ candidate_features.T
    order = np.argsort(-scores, axis=1, kind="stable")
    ranks = np.argmax(order == np.arange(len(order))[:, None], axis=1) + 1
    return {**{f"recall@{k}": float(np.mean(ranks <= k)) for k in [1, 5, 10]},
            "mrr": float(np.mean(1 / ranks)), "queries": len(ranks), "candidates": len(ranks)}
