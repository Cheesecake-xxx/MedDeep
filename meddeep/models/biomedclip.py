import copy
from importlib.metadata import version
import json
from pathlib import Path
import numpy as np
from PIL import Image
from meddeep.storage import digest, file_sha256


def model_signature(cfg: dict, verify: bool = True) -> str:
    directory = cfg["paths"]["model"]
    provenance_file = directory / "provenance.json"
    if not provenance_file.exists():
        raise FileNotFoundError("官方模型尚未下载完成，请运行 python -m scripts.download_model")
    provenance = json.loads(provenance_file.read_text(encoding="utf-8"))
    if provenance["revision"] != cfg["model"]["revision"] or provenance["repo"] != cfg["model"]["repo"]:
        raise ValueError("本地模型与配置指定的版本不一致")
    if provenance["text_config_revision"] != cfg["model"]["tokenizer_revision"]:
        raise ValueError("本地文本模型配置版本不一致")
    if verify:
        for name, expected in provenance["files"].items():
            path = directory / name
            if not path.exists() or file_sha256(path) != expected["sha256"]:
                raise ValueError(f"模型文件校验失败：{name}")
    dependencies = {name: version(name) for name in ["torch", "torchvision", "open_clip_torch", "transformers", "Pillow"]}
    return digest({"provenance": provenance, "dependencies": dependencies,
                   "implementation": "meddeep-frozen-v1", "context_length": 256,
                   "normalize": True, "precision": "float32"})


class BiomedCLIPEncoder:
    """输入 [B,3,224,224] / [B,256]，输出 L2 单位化 [B,512]。"""

    def __init__(self, cfg: dict):
        import torch
        import open_clip
        from open_clip.factory import _MODEL_CONFIGS
        self.signature = model_signature(cfg)
        requested = cfg["model"]["device"]
        if requested == "auto":
            requested = "cuda" if torch.cuda.is_available() else "cpu"
        if requested not in {"cpu", "cuda"}:
            raise ValueError("device 必须是 auto/cpu/cuda")
        if requested == "cuda" and not torch.cuda.is_available():
            raise RuntimeError("请求 CUDA，但当前 PyTorch 未检测到可用 CUDA")
        self.device = torch.device(requested)
        torch.set_num_threads(int(cfg["model"].get("cpu_threads", 4)))
        torch.manual_seed(cfg["seed"])
        directory: Path = cfg["paths"]["model"]
        config = json.loads((directory / "open_clip_config.json").read_text(encoding="utf-8"))
        model_cfg = copy.deepcopy(config["model_cfg"])
        # 官方模型卡的 local config 加载方法；固定 OpenCLIP 版本并验证真实推理。
        # 本地 AutoConfig + 本地 tokenizer，避免每次查询联网，亦不载入额外 BERT 权重。
        model_cfg["text_cfg"]["hf_model_name"] = str(directory / "text_config")
        model_cfg["text_cfg"]["hf_tokenizer_name"] = str(directory)
        name = "meddeep_biomedclip_" + self.signature[:12]
        _MODEL_CONFIGS[name] = model_cfg
        self.model, _, self.preprocess = open_clip.create_model_and_transforms(
            name, pretrained=str(directory / "open_clip_pytorch_model.bin"), pretrained_hf=False,
            **{f"image_{key}": value for key, value in config["preprocess_cfg"].items()})
        self.tokenizer = open_clip.get_tokenizer(name)
        self.model.requires_grad_(False).eval().to(self.device)

    def encode_text(self, texts: list[str]) -> np.ndarray:
        import torch
        if not texts:
            raise ValueError("文本 batch 不能为空")
        tokens = self.tokenizer(texts, context_length=256).to(self.device)
        with torch.inference_mode():
            return self.model.encode_text(tokens, normalize=True).float().cpu().numpy()

    def encode_images(self, images: list[Image.Image]) -> np.ndarray:
        import torch
        if not images:
            raise ValueError("图像 batch 不能为空")
        inputs = torch.stack([self.preprocess(image.convert("RGB")) for image in images]).to(self.device)
        with torch.inference_mode():
            return self.model.encode_image(inputs, normalize=True).float().cpu().numpy()
