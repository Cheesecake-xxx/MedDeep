"""正式数据：元数据随机抽样，按图下载；不扫描全部图像构造 reservoir。

发布者的 source_dataset 同时公开 CSV、文章来源映射和逐张 JPEG。
固定 commit 后只读取小型 CSV，再无放回抽样，避免为抽样遍历 18GB 图像。
官方 Test 保持完整；仅按提前确定的去重规则过滤 Train/Validation。
"""
from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
from io import StringIO, BytesIO
import json
import logging
from pathlib import Path
import re
import time
import numpy as np
import requests
from PIL import Image
from meddeep.storage import atomic_json, digest, file_sha256, write_manifest, read_manifest

LOGGER = logging.getLogger(__name__)
SOURCE = "https://raw.githubusercontent.com/sctg-development/ROCOv2-radiology"
SPLIT_NAMES = {"train": "train", "validation": "valid", "test": "test"}


def caption_key(text: str) -> str:
    return re.sub(r"\W+", " ", text.lower()).strip()


def fetch(url: str) -> bytes:
    for attempt in range(6):
        try:
            response = requests.get(url, timeout=(20, 90))
            response.raise_for_status()
            return response.content
        except requests.RequestException:
            if attempt == 5:
                raise
            time.sleep(min(2**attempt, 10))
    raise AssertionError("unreachable")


def source_metadata(cfg: dict) -> dict[str, list[dict]]:
    directory = cfg["paths"]["data"] / "metadata"
    directory.mkdir(parents=True, exist_ok=True)
    base = f"{SOURCE}/{cfg['dataset']['source_commit']}/source_dataset"
    names = ["license_information.csv"] + [f"{s}_{suffix}.csv" for s in SPLIT_NAMES.values()
                for suffix in ["captions", "concepts_manual"]]

    def cached(name: str):
        path = directory / name
        if not path.exists():
            content = fetch(f"{base}/{name}")
            temp = path.with_suffix(".tmp")
            temp.write_bytes(content)
            temp.replace(path)
        return name, list(csv.DictReader(StringIO(path.read_text(encoding="utf-8-sig"))))

    tables = dict(ThreadPoolExecutor(7).map(cached, names))
    licenses = {row["ID"]: row for row in tables["license_information.csv"]}
    result, invalid = {}, []
    for split, source_split in SPLIT_NAMES.items():
        concepts = {row["ID"]: [x for x in row["CUIs"].split(";") if x]
                    for row in tables[f"{source_split}_concepts_manual.csv"]}
        records = []
        for row in tables[f"{source_split}_captions.csv"]:
            sample_id = row["ID"]
            if not row["Caption"].strip():
                invalid.append({"id": sample_id, "split": split, "reason": "empty source caption", "raw": row})
                continue
            attribution = licenses.get(sample_id, {})
            records.append({"id": sample_id, "caption": row["Caption"], "concepts": concepts.get(sample_id, []),
                "concept_annotation_missing": sample_id not in concepts,
                "split": split, "source_paper_id": attribution.get("PMCID") or None,
                "paper_url": attribution.get("Link") or None, "paper_license": attribution.get("Attribution") or None,
                "image_path": f"{split}/images/{sample_id}.png",
                "source_image_url": f"{base}/{source_split}/{sample_id}.jpg",
                "dataset_repo": cfg["dataset"]["repo"], "dataset_revision": cfg["dataset"]["revision"],
                "source_commit": cfg["dataset"]["source_commit"],
                "dataset_url": "https://huggingface.co/datasets/eltorio/ROCOv2-radiology",
                "dataset_license": "CC-BY-NC-SA-4.0 (HF mirror); original per-paper attribution retained",
                "download_method": "publisher_selective_original_jpeg"})
        if len({r["id"] for r in records}) != len(records):
            raise ValueError("来源 CSV 有重复 ID")
        result[split] = records
    atomic_json(directory / "provenance.json", {"source_commit": cfg["dataset"]["source_commit"],
        "csv_sha256": {name: file_sha256(directory / name) for name in names},
        "actual_split_sizes": {split: len(rows) for split, rows in result.items()}, "invalid_rows": invalid})
    return result


def sample_splits(all_rows: dict[str, list[dict]], sizes: dict, seed: int) -> tuple[dict, dict]:
    """Test 不改变；validation 避开 Test；Train 避开所有官方验证/测试论文和精确图注。

    仅提前使用测试集来源元数据做泄漏排除，不读取测试检索成绩或调参。
    同 split 的重复图注去重后抽样，原始候选数量与过滤数量均记录。
    """
    selected, report = {}, {}
    for offset, split in enumerate(["test", "validation", "train"]):
        protected_splits = {"test": [], "validation": ["test"], "train": ["validation", "test"]}[split]
        protected = [row for s in protected_splits for row in all_rows[s]]
        papers = {row["source_paper_id"] for row in protected if row["source_paper_id"]}
        captions = {caption_key(row["caption"]) for row in protected}
        eligible, seen = [], set()
        for row in all_rows[split]:
            key = caption_key(row["caption"])
            if split != "test" and (row["source_paper_id"] in papers or key in captions or key in seen):
                continue
            seen.add(key)
            eligible.append(row)
        count = sizes[split]
        if count > len(eligible):
            raise ValueError(f"{split} 去污染后仅 {len(eligible)}，不足目标 {count}；不得静默缩减")
        indices = np.random.default_rng(seed + offset).choice(len(eligible), size=count, replace=False)
        # 保持随机选择的顺序；Test 全量时按官方顺序便于复现。
        selected[split] = eligible if count == len(eligible) else [eligible[int(i)] for i in indices]
        report[split] = {"official_count": len(all_rows[split]), "eligible": len(eligible),
                          "selected": count, "seed": seed + offset,
                          "ids": [row["id"] for row in selected[split]]}
    for left, right in [("train", "validation"), ("train", "test"), ("validation", "test")]:
        assert not {r["id"] for r in selected[left]} & {r["id"] for r in selected[right]}
        assert not {r["source_paper_id"] for r in selected[left] if r["source_paper_id"]} & {
            r["source_paper_id"] for r in selected[right] if r["source_paper_id"]}
    return selected, report


def prepare_benchmark(cfg: dict, splits: list[str] | None = None):
    root = cfg["paths"]["data"]
    root.mkdir(parents=True, exist_ok=True)
    selection_file = root / "selection.json"
    selection_cfg = {"sizes": cfg["dataset"]["sizes"], "seed": cfg["seed"], "commit": cfg["dataset"]["source_commit"]}
    if selection_file.exists():
        saved = json.loads(selection_file.read_text(encoding="utf-8"))
        if saved["config"] != selection_cfg:
            raise ValueError("抽样配置变化，请使用新数据目录，禁止覆盖已冻结清单")
        selected = saved["records"]
    else:
        metadata = source_metadata(cfg)
        selected, report = sample_splits(metadata, cfg["dataset"]["sizes"], cfg["seed"])
        atomic_json(selection_file, {"config": selection_cfg, "report": report, "records": selected})
        LOGGER.info("确定性抽样及论文去污染完成：%s", {s: (r["eligible"], r["selected"]) for s, r in report.items()})
    for split in splits or ["train", "validation", "test"]:
        destination = root / split / "records"
        destination.mkdir(parents=True, exist_ok=True)
        rows = selected[split]

        def download(row: dict) -> dict:
            record_file = destination / f"{row['id']}.json"
            image_path = root / row["image_path"]
            if record_file.exists() and image_path.exists():
                record = json.loads(record_file.read_text(encoding="utf-8"))
                if file_sha256(image_path) == record["image_sha256"]:
                    return record
            raw = fetch(row["source_image_url"])
            with Image.open(BytesIO(raw)) as image:
                image = image.convert("RGB")
                image_path.parent.mkdir(parents=True, exist_ok=True)
                temp = image_path.with_suffix(".png.tmp")
                image.save(temp, format="PNG")
                temp.replace(image_path)
                # 像素均值哈希仅作近重复候选，不能等同严格内容相同。
                small = np.asarray(image.resize((8, 8)).convert("L"))
                phash = np.packbits(small >= small.mean()).tobytes().hex()
            record = {**row, "image_sha256": file_sha256(image_path), "average_hash": phash,
                      "source_jpeg_sha256": __import__("hashlib").sha256(raw).hexdigest()}
            atomic_json(record_file, record)
            return record

        completed = {}
        with ThreadPoolExecutor(cfg["dataset"]["workers"]) as pool:
            futures = [pool.submit(download, row) for row in rows]
            for future in as_completed(futures):
                row = future.result()
                completed[row["id"]] = row
                if len(completed) % 100 == 0:
                    LOGGER.info("%s 下载/校验 %s/%s", split, len(completed), len(rows))
        write_manifest(root / split / "manifest.jsonl", [completed[row["id"]] for row in rows])
        atomic_json(root / split / "provenance.json", {"selection_digest": digest(rows),
            "count": len(rows), "source_commit": cfg["dataset"]["source_commit"], "split": split})
