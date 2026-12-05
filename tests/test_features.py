"""仅以合成张量检查缓存工程不变量，不作为真实模型效果证据。"""
from pathlib import Path
import numpy as np
from PIL import Image
import pytest
import meddeep.features as features
from meddeep.storage import digest, file_sha256, write_manifest


@pytest.fixture
def fixture_bundle(tmp_path, monkeypatch):
    cfg = {"dataset": {"split": "train"}, "model": {"batch_size": 2},
           "paths": {"data": tmp_path / "data", "features": tmp_path / "indexes"}}
    root = cfg["paths"]["data"]
    root.mkdir()
    records = []
    for i in range(3):
        path = root / f"{i}.png"
        Image.new("RGB", (8, 8), color=(i * 50, 0, 0)).save(path)
        records.append({"id": f"test_{i}", "image_path": path.name, "image_sha256": file_sha256(path), "caption": f"fixture {i}"})
    manifest = root / "train" / "manifest.jsonl"
    write_manifest(manifest, records)
    monkeypatch.setattr(features, "model_signature", lambda cfg, verify=True: "test-signature")

    class FakeEncoder:
        signature = "test-signature"
        device = "test-only"
        encoded = 0

        def __init__(self, cfg):
            pass

        def encode_images(self, images):
            self.__class__.encoded += len(images)
            return np.tile(np.eye(1, 512, dtype="float32"), (len(images), 1))

        def encode_text(self, texts):
            return np.tile(np.eye(1, 512, k=1, dtype="float32"), (len(texts), 1))

    return cfg, records, manifest, FakeEncoder


def test_resume_reuses_completed_pairs_and_repairs_corrupt_cache(fixture_bundle):
    cfg, records, manifest, encoder = fixture_bundle
    first = features.extract_features(cfg, encoder)
    assert first["encoded"] == 3
    second = features.extract_features(cfg, encoder)
    assert second["cache_hits"] == 3 and second["encoded"] == 0
    assert encoder.encoded == 3
    cache = cfg["paths"]["features"] / "train" / "samples"
    next(cache.glob("*.npz")).write_bytes(b"interrupted write fixture")
    third = features.extract_features(cfg, encoder)
    assert third["encoded"] == 1 and third["cache_hits"] == 2
    loaded_records, images, texts, _ = features.load_bundle(cfg)
    assert [row["id"] for row in loaded_records] == [row["id"] for row in records]
    assert images.shape == texts.shape == (3, 512)


def test_changed_metadata_invalidates_only_that_sample(fixture_bundle):
    cfg, records, manifest, encoder = fixture_bundle
    features.extract_features(cfg, encoder)
    records[1]["caption"] = "changed caption fixture"
    write_manifest(manifest, records)
    report = features.extract_features(cfg, encoder)
    assert report["encoded"] == 1 and report["cache_hits"] == 2


def test_manifest_reorder_is_rejected_until_rebuild(fixture_bundle):
    cfg, records, manifest, encoder = fixture_bundle
    features.extract_features(cfg, encoder)
    write_manifest(manifest, records[::-1])
    with pytest.raises(ValueError, match="严格对齐"):
        features.load_bundle(cfg)


def test_changed_image_fails_hash_check(fixture_bundle):
    cfg, records, manifest, encoder = fixture_bundle
    Image.new("RGB", (8, 8), color=(10, 10, 10)).save(cfg["paths"]["data"] / records[0]["image_path"])
    with pytest.raises(ValueError, match="哈希"):
        features.extract_features(cfg, encoder)


def test_interrupted_batch_resumes_from_last_completed_pair(fixture_bundle):
    cfg, records, manifest, encoder = fixture_bundle

    class InterruptedEncoder(encoder):
        calls = 0

        def encode_images(self, images):
            self.calls += 1
            if self.calls == 2:
                raise RuntimeError("simulated interruption after first saved batch")
            return super().encode_images(images)

    with pytest.raises(RuntimeError, match="simulated interruption"):
        features.extract_features(cfg, InterruptedEncoder)
    report = features.extract_features(cfg, encoder)
    assert report["cache_hits"] == 2 and report["encoded"] == 1


def test_incremental_manifest_encodes_only_new_id(fixture_bundle):
    cfg, records, manifest, encoder = fixture_bundle
    features.extract_features(cfg, encoder)
    path = cfg["paths"]["data"] / "new.png"
    Image.new("RGB", (8, 8), color=(0, 30, 0)).save(path)
    records.append({"id": "test_new", "image_path": path.name, "image_sha256": file_sha256(path),
                    "caption": "new fixture sample"})
    write_manifest(manifest, records)
    report = features.extract_features(cfg, encoder)
    assert report["cache_hits"] == 3 and report["encoded"] == 1
    rows, images, texts, _ = features.load_bundle(cfg)
    assert rows[-1]["id"] == "test_new" and images.shape == texts.shape == (4, 512)
