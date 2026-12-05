import json
import logging
from pathlib import Path
from time import perf_counter
from typing import Callable
from zipfile import BadZipFile
import numpy as np
from PIL import Image
from meddeep.models.biomedclip import BiomedCLIPEncoder, model_signature
from meddeep.storage import atomic_json, atomic_npz, digest, file_sha256, read_manifest

LOGGER = logging.getLogger(__name__)


def validate_features(array: np.ndarray, count: int | None = None) -> None:
    if array.ndim != 2 or array.shape[1] != 512 or (count is not None and array.shape[0] != count):
        raise ValueError(f"特征必须是 [N,512]，实际为 {array.shape}")
    if not np.isfinite(array).all() or not np.allclose(np.linalg.norm(array, axis=1), 1, atol=1e-4):
        raise ValueError("特征含非有限值或未经 L2 单位化")


def feature_key(record: dict, signature: str) -> str:
    return digest({"record": record, "model": signature})


def extract_features(cfg: dict, encoder_factory: Callable = BiomedCLIPEncoder) -> dict:
    """按 ID 保存原子缓存；已验证完成的图文对不重新编码。"""
    start = perf_counter()
    split = cfg["dataset"]["split"]
    manifest = cfg["paths"]["data"] / split / "manifest.jsonl"
    records = read_manifest(manifest)
    signature = model_signature(cfg)
    cache = cfg["paths"]["features"] / split / "samples"
    cache.mkdir(parents=True, exist_ok=True)
    ready: dict[str, tuple[np.ndarray, np.ndarray]] = {}
    pending = []
    for record in records:
        image_path = cfg["paths"]["data"] / record["image_path"]
        if file_sha256(image_path) != record["image_sha256"]:
            raise ValueError(f"图像哈希不匹配：{record['id']}")
        key = feature_key(record, signature)
        path = cache / f"{key}.npz"
        try:
            with np.load(path, allow_pickle=False) as item:
                image, text = item["image"], item["text"]
                if str(item["id"]) != record["id"] or str(item["key"]) != key:
                    raise ValueError("缓存 ID/内容签名不匹配")
                validate_features(image, 1)
                validate_features(text, 1)
                ready[record["id"]] = (image[0], text[0])
        except (OSError, ValueError, KeyError, EOFError, BadZipFile):
            pending.append(record)
    hits = len(ready)
    device = "cache-only"
    if pending:
        encoder = encoder_factory(cfg)
        if encoder.signature != signature:
            raise ValueError("编码器版本与缓存签名不一致")
        device = str(encoder.device)
        batch_size = cfg["model"]["batch_size"]
        for offset in range(0, len(pending), batch_size):
            batch = pending[offset:offset + batch_size]
            images = []
            for record in batch:
                with Image.open(cfg["paths"]["data"] / record["image_path"]) as image:
                    images.append(image.convert("RGB"))
            image_features = encoder.encode_images(images)
            text_features = encoder.encode_text([row["caption"] for row in batch])
            validate_features(image_features, len(batch))
            validate_features(text_features, len(batch))
            for record, image, text in zip(batch, image_features, text_features, strict=True):
                key = feature_key(record, signature)
                atomic_npz(cache / f"{key}.npz", id=np.array(record["id"]), key=np.array(key),
                           image=image[None].astype("float32"), text=text[None].astype("float32"))
                ready[record["id"]] = (image, text)
            LOGGER.info("真实编码 %s/%s 对，device=%s", min(offset + batch_size, len(pending)), len(pending), device)
    images = np.stack([ready[row["id"]][0] for row in records]).astype("float32")
    texts = np.stack([ready[row["id"]][1] for row in records]).astype("float32")
    directory = cfg["paths"]["features"] / split
    atomic_npz(directory / "features.npz", ids=np.array([row["id"] for row in records]),
               image=images, text=texts, model_signature=np.array(signature),
               manifest_digest=np.array(digest(records)))
    report = {"count": len(records), "encoded": len(pending), "cache_hits": hits,
              "model_signature": signature, "manifest_digest": digest(records),
              "dimension": 512, "device": device, "seconds": perf_counter() - start}
    atomic_json(directory / "build_report.json", report)
    return report


def load_bundle(cfg: dict) -> tuple[list[dict], np.ndarray, np.ndarray, str]:
    split = cfg["dataset"]["split"]
    records = read_manifest(cfg["paths"]["data"] / split / "manifest.jsonl")
    path = cfg["paths"]["features"] / split / "features.npz"
    if not path.exists():
        raise FileNotFoundError("尚无真实特征库，请运行 python -m scripts.build_index")
    with np.load(path, allow_pickle=False) as bundle:
        if list(bundle["ids"]) != [row["id"] for row in records] or str(bundle["manifest_digest"]) != digest(records):
            raise ValueError("特征与元数据未严格对齐，请重新构建索引")
        signature = str(bundle["model_signature"])
        if signature != model_signature(cfg, verify=False):
            raise ValueError("特征模型版本与当前模型或依赖不匹配")
        images, texts = bundle["image"].copy(), bundle["text"].copy()
    validate_features(images, len(records))
    validate_features(texts, len(records))
    return records, images, texts, signature
