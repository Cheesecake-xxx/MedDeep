import numpy as np
import pytest
from meddeep.retrieval.index import ExactIndex, normalize
from meddeep.evaluation.metrics import paired_metrics


def test_cosine_ranking_is_scale_invariant_and_excludes_self():
    index = ExactIndex(np.array([[5, 0], [1, 1], [-2, 0]], dtype="float32"), ["a", "b", "c"])
    result = index.search(np.array([9, 0]), 99, exclude_id="a")
    assert [position for position, _ in result] == [1, 2]
    assert result[0][1] == pytest.approx(2**-0.5)
    assert result[1][1] == pytest.approx(-1)


def test_ties_keep_manifest_order_and_faiss_missing_has_fallback():
    vectors = np.array([[1, 0], [1, 0], [0, 1]], dtype="float32")
    numpy_index = ExactIndex(vectors, ["first", "second", "third"])
    fallback_index = ExactIndex(vectors, ["first", "second", "third"], backend="faiss")
    assert numpy_index.search(vectors[0], 2) == fallback_index.search(vectors[0], 2)
    assert [i for i, _ in numpy_index.search(vectors[0], 2)] == [0, 1]


@pytest.mark.parametrize("query", [[0, 0], [np.nan, 1], [np.inf, 0]])
def test_normalization_rejects_invalid_vectors(query):
    with pytest.raises(ValueError):
        normalize(query)


def test_index_rejects_ambiguous_alignment_and_bad_queries():
    with pytest.raises(ValueError):
        ExactIndex(np.eye(2), ["same", "same"])
    index = ExactIndex(np.eye(2), ["a", "b"])
    with pytest.raises(ValueError):
        index.search(np.array([1, 0, 0]), 1)
    with pytest.raises(ValueError):
        index.search(np.array([[1, 0]]), 1)
    with pytest.raises(ValueError):
        index.search(np.array([1, 0]), 0)


def test_paired_metrics_match_hand_calculated_ranks():
    image = np.eye(3, dtype="float32")
    text = np.array([[1, 0, 0], [0.9, 0.8, 0.1], [0.8, 0.7, 0.6]], dtype="float32")
    report = paired_metrics(text, image)
    assert report["recall@1"] == pytest.approx(1 / 3)
    assert report["mrr"] == pytest.approx((1 + 1/2 + 1/3) / 3)
    assert report["recall@5"] == 1
