from pathlib import Path
import os
import yaml

ROOT = Path(__file__).resolve().parents[1]


def load_config(path: str | Path = "configs/smoke.yaml") -> dict:
    path = Path(path)
    if not path.is_absolute():
        path = ROOT / path
    with path.open(encoding="utf-8") as handle:
        cfg = yaml.safe_load(handle)
    if cfg["dataset"]["split"] not in {"train", "validation", "test"}:
        raise ValueError("必须选择官方 train/validation/test 划分")
    if not 1 <= int(cfg["dataset"]["count"]) <= 10000:
        raise ValueError("样本数需为 1–10000，本轮 smoke 默认 32")
    if int(cfg["model"]["batch_size"]) < 1:
        raise ValueError("batch_size 必须为正数")
    for key, value in cfg["paths"].items():
        item = Path(value)
        cfg["paths"][key] = item if item.is_absolute() else ROOT / item
    return cfg


def configure_runtime() -> None:
    """缓存仅写入项目；在 Hugging Face 库导入前调用。"""
    os.environ.setdefault("HF_HOME", str(ROOT / ".cache" / "huggingface"))
    os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
    os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
    os.environ.setdefault("HF_HUB_DOWNLOAD_TIMEOUT", "120")
    os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
    os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")
    os.environ.setdefault("MPLCONFIGDIR", str(ROOT / ".cache" / "matplotlib"))
