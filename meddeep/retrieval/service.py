import re
import json
from pathlib import Path
from zipfile import BadZipFile
from time import perf_counter
import numpy as np
from meddeep.features import load_bundle
from meddeep.features import validate_features
from meddeep.models.biomedclip import BiomedCLIPEncoder
from meddeep.retrieval.index import ExactIndex,normalize
from meddeep.storage import atomic_npz,digest,file_sha256


class RetrievalService:
    def __init__(self, cfg: dict, checkpoint: str | Path | None = None):
        self.cfg = cfg
        self.records, self.image_features, self.text_features, self.signature = load_bundle(cfg)
        ids = [row["id"] for row in self.records]
        self.projection = None
        self.checkpoint_sha = None
        if checkpoint is not None:
            from meddeep.training.engine import load_projection,project_numpy,resolve_device
            self.projection_device = resolve_device(cfg["model"]["device"])
            self.checkpoint_sha = file_sha256(Path(checkpoint))
            self.projection,state = load_projection(Path(checkpoint),self.projection_device)
            identity = digest(json.loads((cfg["paths"]["model"] / "provenance.json").read_text(encoding="utf-8")))
            if identity != state["contract"]["base_model_identity"]:
                raise ValueError("投影训练使用的基础权重/配置与当前 BiomedCLIP 不同")
            # CPU/GPU 环境有不同 runtime 签名，但同一预训练权重与预处理可复用投影。
            # 新索引独立保存，以原始特征签名、manifest、checkpoint SHA 和设备绑定。
            key = digest({"base":self.signature,"manifest":digest(self.records),
                          "checkpoint":self.checkpoint_sha,"device":str(self.projection_device)})
            cache = cfg["paths"]["features"].parent / "projected" / cfg["dataset"]["split"] / f"{key}.npz"
            try:
                with np.load(cache,allow_pickle=False) as item:
                    if list(item["ids"]) != ids or str(item["key"]) != key:
                        raise ValueError("投影缓存错位")
                    text,image = item["text"],item["image"]
                    validate_features(text,len(ids)); validate_features(image,len(ids))
            except (OSError,ValueError,KeyError,BadZipFile,EOFError):
                text,image = project_numpy(self.projection,self.text_features,self.image_features,self.projection_device)
                atomic_npz(cache,ids=np.array(ids),key=np.array(key),text=text,image=image)
            self.text_features,self.image_features = text,image
        self.id_to_position = {sample_id: i for i, sample_id in enumerate(ids)}
        backend = cfg["retrieval"]["backend"]
        self.images = ExactIndex(self.image_features, ids, backend)
        self.texts = ExactIndex(self.text_features, ids, backend)
        self.encoder = None

    def _text_query(self, text: str) -> np.ndarray:
        text = text.strip()
        if not text:
            raise ValueError("请输入英文医学查询")
        if re.search(r"[\u3400-\u9fff]", text):
            raise ValueError("中文自由文本尚未验证，请选择中英对照示例或输入英文")
        if self.encoder is None:
            self.encoder = BiomedCLIPEncoder(self.cfg)
            if self.encoder.signature != self.signature:
                raise ValueError("查询模型与索引模型不一致")
        query = self.encoder.encode_text([text])
        if self.projection is not None:
            import torch
            with torch.inference_mode():
                query = self.projection.text_head(torch.as_tensor(query,device=self.projection_device)).cpu().numpy()
        return query[0]

    def search(self, mode: str, text: str = "", image_id: str | None = None, k: int = 5,
               text_weight: float = 0.5) -> dict:
        start = perf_counter()
        if mode == "text_to_image":
            query = self._text_query(text)
            positions = self.images.search(query, k)
        elif mode in {"image_to_text", "image_to_image"}:
            if image_id not in self.id_to_position:
                raise ValueError("请选择检索库中的真实图像 ID")
            query = self.image_features[self.id_to_position[image_id]]
            index = self.texts if mode == "image_to_text" else self.images
            positions = index.search(query, k, exclude_id=image_id if mode == "image_to_image" else None)
        elif mode == "image_text_to_image":
            if not 0 <= text_weight <= 1:
                raise ValueError("文字权重必须位于 [0,1]")
            if image_id not in self.id_to_position:
                raise ValueError("请选择检索库中的真实图像 ID")
            image_query = self.image_features[self.id_to_position[image_id]]
            if text_weight == 0:
                query = image_query
            else:
                text_query = self._text_query(text)
                query = normalize(text_weight*text_query+(1-text_weight)*image_query)
            positions = self.images.search(query,k,exclude_id=image_id if text_weight < 1 else None)
        else:
            raise ValueError("不支持的检索模式")
        return {"mode": mode, "query_text": text, "query_image_id": image_id,
                "seconds": perf_counter() - start, "backend": self.images.backend,
                "model": "MedDeep Trained Model" if self.projection is not None else "Original BiomedCLIP",
                "checkpoint_sha256":self.checkpoint_sha,"text_weight":text_weight,
                "results": [{"rank": rank + 1, "score": score, **self.records[i]}
                            for rank, (i, score) in enumerate(positions)]}
