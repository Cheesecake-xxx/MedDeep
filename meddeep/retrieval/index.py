import numpy as np


def normalize(vector: np.ndarray) -> np.ndarray:
    vector = np.asarray(vector, dtype="float32")
    norm = np.linalg.norm(vector, axis=-1, keepdims=True)
    if not np.isfinite(vector).all() or np.any(norm < 1e-12):
        raise ValueError("向量必须有限且非零")
    return vector / norm


class ExactIndex:
    def __init__(self, vectors: np.ndarray, ids: list[str], backend: str = "numpy"):
        if vectors.ndim != 2 or not len(vectors) or len(vectors) != len(ids) or len(set(ids)) != len(ids):
            raise ValueError("索引向量必须非空且与唯一 ID 一一对应")
        self.vectors = np.ascontiguousarray(normalize(vectors), dtype="float32")
        self.ids = ids
        self.backend = backend
        self.index = None
        if backend == "faiss":
            try:
                import faiss
                self.index = faiss.IndexFlatIP(self.vectors.shape[1])
                self.index.add(self.vectors)
            except ImportError:
                self.backend = "numpy"
        elif backend != "numpy":
            raise ValueError("backend 必须是 numpy/faiss")

    def search(self, query: np.ndarray, k: int, exclude_id: str | None = None) -> list[tuple[int, float]]:
        if k < 1:
            raise ValueError("k 必须为正数")
        query = np.asarray(query, dtype="float32")
        if query.ndim != 1 or len(query) != self.vectors.shape[1]:
            raise ValueError("查询必须是与索引维度相同的一维向量")
        query = normalize(query)
        if self.index is None:
            scores = self.vectors @ query
        else:
            values, positions = self.index.search(query[None], len(self.ids))
            scores = np.empty(len(self.ids), dtype="float32")
            scores[positions[0]] = values[0]
        # stable 排序使同分时按 manifest 顺序返回，便于复现。
        order = np.argsort(-scores, kind="stable")
        selected = [int(i) for i in order if self.ids[i] != exclude_id][:k]
        return [(i, float(scores[i])) for i in selected]
