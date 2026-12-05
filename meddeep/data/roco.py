from io import BytesIO
from itertools import islice
from pathlib import Path
import logging
import re
import time
import requests
from PIL import Image
from meddeep.storage import atomic_json, file_sha256, read_manifest, write_manifest

LOGGER = logging.getLogger(__name__)
DATASET_URL = "https://huggingface.co/datasets/eltorio/ROCOv2-radiology"


def iter_streaming(cfg: dict):
    from datasets import load_dataset
    ds = cfg["dataset"]
    stream = load_dataset(ds["repo"], split=ds["split"], revision=ds["revision"],
                          streaming=True, cache_dir=str(cfg["paths"]["data"] / "hf_cache"),
                          batch_size=8)
    expected = {"image", "image_id", "caption", "cui"}
    if set(stream.features) != expected:
        raise ValueError(f"数据 schema 改变：{stream.features}")
    yield from islice(stream, ds["count"])


def iter_viewer(cfg: dict):
    """同仓库 rows API 的显式备用传输，校验图片地址内的固定 revision。"""
    ds = cfg["dataset"]
    for offset in range(0, ds["count"], 20):
        response = requests.get("https://datasets-server.huggingface.co/rows", params={
            "dataset": ds["repo"], "config": "default", "split": ds["split"],
            "offset": offset, "length": min(20, ds["count"] - offset),
            "_refresh": int(time.time())}, timeout=60)
        response.raise_for_status()
        payload = response.json()
        if {f["name"] for f in payload["features"]} != {"image", "image_id", "caption", "cui"}:
            raise ValueError("viewer schema 不匹配")
        if not payload["rows"]:
            raise ValueError("viewer 未返回足够样本")
        for wrapped in payload["rows"]:
            if wrapped.get("truncated_cells"):
                raise ValueError("viewer 返回截断字段，拒绝保存")
            row = wrapped["row"]
            url = row["image"]["src"]
            if f"/--/{ds['revision']}/--/" not in url:
                raise ValueError("viewer 版本与固定 revision 不一致，拒绝混入样本")
            result = requests.get(url, timeout=60)
            result.raise_for_status()
            row["image"] = Image.open(BytesIO(result.content)).convert("RGB")
            yield row


def prepare_data(cfg: dict, method: str | None = None) -> Path:
    ds = cfg["dataset"]
    method = method or ds["method"]
    target = cfg["paths"]["data"] / ds["split"]
    manifest = target / "manifest.jsonl"
    records = read_manifest(manifest) if manifest.exists() else []
    if len(records) > ds["count"]:
        raise ValueError("已有样本多于请求数量；请使用新数据目录，避免静默截断")
    for row in records:
        if row["dataset_revision"] != ds["revision"] or row["split"] != ds["split"]:
            raise ValueError("已有 manifest 版本/划分不匹配")
        image_path = cfg["paths"]["data"] / row["image_path"]
        if not image_path.exists() or file_sha256(image_path) != row["image_sha256"]:
            raise ValueError(f"图像缺失或损坏：{row['id']}；请恢复原图或使用新目录")
    if len(records) == ds["count"]:
        LOGGER.info("数据缓存完整，复用 %s 对", len(records))
        return manifest
    iterator = iter_streaming(cfg) if method == "streaming" else iter_viewer(cfg)
    for index, row in enumerate(iterator):
        sample_id = row["image_id"]
        if not re.fullmatch(r"ROCOv2_2023_" + ds["split"] + r"_\d+", sample_id):
            # validation 的实际 ID 前缀可能是 valid，核实后兼容。
            if not (ds["split"] == "validation" and re.fullmatch(r"ROCOv2_2023_valid_\d+", sample_id)):
                raise ValueError(f"样本 ID 与官方划分不符：{sample_id}")
        if index < len(records):
            if records[index]["id"] != sample_id or records[index]["caption"] != row["caption"]:
                raise ValueError("续跑遇到样本顺序或内容变化")
            continue
        image = row["image"].convert("RGB")
        relative = Path(ds["split"]) / "images" / f"{sample_id}.png"
        output_path = cfg["paths"]["data"] / relative
        output_path.parent.mkdir(parents=True, exist_ok=True)
        temp = output_path.with_suffix(".png.tmp")
        image.save(temp, format="PNG")
        temp.replace(output_path)
        records.append({"id": sample_id, "caption": row["caption"], "concepts": list(row["cui"]),
                        "split": ds["split"], "image_path": relative.as_posix(),
                        "image_sha256": file_sha256(output_path),
                        "dataset_repo": ds["repo"], "dataset_revision": ds["revision"],
                        "dataset_url": DATASET_URL, "dataset_license": "CC-BY-NC-SA-4.0 (HF mirror)",
                        "paper_url": None, "paper_license": None, "source_paper_id": None,
                        "download_method": method})
        write_manifest(manifest, records)
        LOGGER.info("保存真实样本 %s/%s：%s", len(records), ds["count"], sample_id)
        if len(records) == ds["count"]:
            break
    if len(records) != ds["count"]:
        raise ValueError(f"仅取得 {len(records)} 对，未达到 {ds['count']}")
    atomic_json(target / "provenance.json", {"repo": ds["repo"], "revision": ds["revision"],
                "split": ds["split"], "count": len(records), "method": method,
                "fields": ["image", "image_id", "caption", "cui"],
                "selection": "first N rows in official split; not random or representative"})
    return manifest
