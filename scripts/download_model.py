"""固定 revision 下载官方权重与 tokenizer，不下载额外 BERT 权重。"""
import argparse
import logging
import hashlib
from pathlib import Path
import time
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from meddeep.config import load_config
from meddeep.storage import atomic_json, file_sha256

LOGGER = logging.getLogger(__name__)


def git_blob_sha(path: Path) -> str:
    content = path.read_bytes()
    return hashlib.sha1(f"blob {len(content)}\0".encode() + content).hexdigest()


def download(session: requests.Session, repo: str, revision: str, name: str,
             target: Path, expected_sha: str | None = None, expected_blob: str | None = None) -> dict:
    valid_existing = target.exists() and (
        (expected_sha and file_sha256(target) == expected_sha) or
        (not expected_sha and expected_blob and git_blob_sha(target) == expected_blob))
    if valid_existing:
        LOGGER.info("复用 %s", target.name)
        return {"sha256": file_sha256(target), "bytes": target.stat().st_size}
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(target.suffix + ".part")
    if partial.exists() and expected_sha and file_sha256(partial) == expected_sha:
        partial.replace(target)
        return {"sha256": expected_sha, "bytes": target.stat().st_size}
    offset = partial.stat().st_size if partial.exists() else 0
    # 时间参数避免代理返回已过期的 Xet/CDN 签名；Range 支持续传。
    url = f"https://huggingface.co/{repo}/resolve/{revision}/{name}"
    with session.get(url, params={"download": "true", "_refresh": time.time_ns()},
                     headers={"Range": f"bytes={offset}-"} if offset else {},
                     stream=True, timeout=(30, 120)) as response:
        response.raise_for_status()
        resume = offset > 0 and response.status_code == 206
        if resume and not response.headers.get("Content-Range", "").startswith(f"bytes {offset}-"):
            raise ValueError("断点续传 Content-Range 与本地字节偏移不匹配")
        received = offset if resume else 0
        last_log = received
        with partial.open("ab" if resume else "wb") as handle:
            for chunk in response.iter_content(1024 * 1024):
                handle.write(chunk)
                received += len(chunk)
                if received > 1500 * 1024**2:
                    raise ValueError("单文件超过 1.5 GiB 下载上限")
                if received - last_log >= 64 * 1024**2:
                    LOGGER.info("%s 已下载 %.0f MiB", name, received / 1024**2)
                    last_log = received
    actual_sha = file_sha256(partial)
    if expected_sha and actual_sha != expected_sha:
        raise ValueError(f"{name} SHA256 与 HF LFS 元数据不符；保留 .part 供排查")
    if not expected_sha and expected_blob and git_blob_sha(partial) != expected_blob:
        raise ValueError(f"{name} 与固定 revision 的 Git blob 不符")
    partial.replace(target)
    return {"sha256": actual_sha, "bytes": target.stat().st_size}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/smoke.yaml")
    args = parser.parse_args()
    cfg = load_config(args.config)
    model_cfg, target = cfg["model"], cfg["paths"]["model"]
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    session = requests.Session()
    session.mount("https://", HTTPAdapter(max_retries=Retry(total=4, backoff_factor=1,
                      status_forcelist=[429, 500, 502, 503, 504])))
    response = session.get(f"https://huggingface.co/api/models/{model_cfg['repo']}/revision/{model_cfg['revision']}",
                           params={"blobs": "true"}, timeout=60)
    response.raise_for_status()
    metadata = response.json()
    if metadata["sha"] != model_cfg["revision"]:
        raise ValueError("模型版本不匹配")
    siblings = {row["rfilename"]: row for row in metadata["siblings"]}
    files = {}
    for name in ["open_clip_config.json", "tokenizer_config.json", "tokenizer.json", "special_tokens_map.json",
                 "vocab.txt", "LICENSE.md", "open_clip_pytorch_model.bin"]:
        expected = siblings[name].get("lfs", {}).get("sha256")
        for attempt in range(6):
            try:
                files[name] = download(session, model_cfg["repo"], model_cfg["revision"], name,
                                       target / name, expected, siblings[name].get("blobId"))
                break
            except requests.RequestException as error:
                if attempt == 5:
                    raise
                LOGGER.warning("连接中断，保留已下载部分并重试 %s/6：%s", attempt + 1, type(error).__name__)
                time.sleep(min(attempt + 1, 5))
    bert_revision = model_cfg["tokenizer_revision"]
    files["text_config/config.json"] = download(session, model_cfg["tokenizer_repo"], bert_revision,
                                                "config.json", target / "text_config" / "config.json")
    atomic_json(target / "provenance.json", {"repo": model_cfg["repo"], "revision": model_cfg["revision"],
                "text_config_repo": model_cfg["tokenizer_repo"], "text_config_revision": bert_revision,
                "license": "MIT; see model card intended-use limitations", "files": files})
    LOGGER.info("官方模型与配置下载并校验完成：%s", target)


if __name__ == "__main__":
    main()
