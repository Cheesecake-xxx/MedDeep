"""真实局部特征缓存；预训练投影外推未经过区域监督。"""
import json
from pathlib import Path
import numpy as np
import torch
from PIL import Image
from torch.nn import functional as F
from meddeep.models.biomedclip import BiomedCLIPEncoder,model_signature
from meddeep.storage import atomic_npz,digest,file_sha256
from scripts.audit_local_features import meaningful_token


class LocalFeatureStore:
    def __init__(self,cfg: dict):
        self.cfg=cfg; self.encoder=None
        self.signature=model_signature(cfg)
        self.root=cfg["paths"]["features"].parent / "local_phase3a"

    def key(self,row: dict):
        return digest({"record":row,"model":self.signature,"local_version":"v1-valid-wordpiece-postnorm-pretrained-proj"})

    def encode_query(self,text: str) -> dict:
        import re
        if not text.strip() or re.search(r'[\u3400-\u9fff]',text): raise ValueError('请输入英文；中文自由查询未验证')
        from transformers import AutoTokenizer
        if self.encoder is None: self.encoder=BiomedCLIPEncoder(self.cfg)
        tokenizer=AutoTokenizer.from_pretrained(str(self.cfg['paths']['model']),local_files_only=True)
        e=tokenizer(text,return_special_tokens_mask=True,return_offsets_mapping=True,return_tensors='pt',truncation=True,max_length=256)
        tokens=tokenizer.convert_ids_to_tokens(e['input_ids'][0].tolist())
        valid=e['attention_mask'][0].bool() & ~e['special_tokens_mask'][0].bool() & torch.tensor([meaningful_token(t) for t in tokens])
        if not valid.any(): raise ValueError('无有效 Token')
        with torch.inference_mode():
            hidden=self.encoder.model.text.transformer(input_ids=e['input_ids'].to(self.encoder.device),attention_mask=e['attention_mask'].to(self.encoder.device)).last_hidden_state
            projected=F.normalize(self.encoder.model.text.proj(hidden),dim=-1)[0].cpu().numpy()[valid.numpy()]
        return {'text':projected,'tokens':np.array(tokens)[valid.numpy()],'offsets':e['offset_mapping'][0].numpy()[valid.numpy()]}

    def get_many(self,rows: list[dict],batch_size: int=8) -> list[dict]:
        result={}; pending=[]
        for row in rows:
            key=self.key(row); path=self.root / f"{key}.npz"
            try:
                with np.load(path,allow_pickle=False) as f:
                    if str(f["key"])!=key: raise ValueError("缓存签名不一致")
                    item={name:f[name].copy() for name in f.files}
                    if item["patch"].shape!=(196,512) or not np.isfinite(item["patch"]).all(): raise ValueError("缓存损坏")
                    result[row["id"]]=item
            except (OSError,ValueError,KeyError):
                pending.append(row)
        if pending and self.encoder is None: self.encoder=BiomedCLIPEncoder(self.cfg)
        if pending:
            from transformers import AutoTokenizer
            tokenizer=AutoTokenizer.from_pretrained(str(self.cfg["paths"]["model"]),local_files_only=True)
            model=self.encoder.model; device=self.encoder.device
            for start in range(0,len(pending),batch_size):
                batch=pending[start:start+batch_size]
                encoded=tokenizer([r["caption"] for r in batch],padding=True,truncation=True,max_length=256,
                    return_special_tokens_mask=True,return_offsets_mapping=True,return_tensors="pt")
                tokens=[tokenizer.convert_ids_to_tokens(ids.tolist()) for ids in encoded["input_ids"]]
                masks=encoded["attention_mask"].bool() & ~encoded["special_tokens_mask"].bool()
                masks &= torch.tensor([[meaningful_token(t) for t in ts] for ts in tokens])
                images=[]
                for row in batch:
                    path=self.cfg["paths"]["data"] / row["image_path"]
                    if file_sha256(path)!=row["image_sha256"]: raise ValueError("图像内容变化")
                    with Image.open(path) as im: images.append(self.encoder.preprocess(im.convert("RGB")))
                with torch.inference_mode():
                    hidden=model.text.transformer(input_ids=encoded["input_ids"].to(device),attention_mask=encoded["attention_mask"].to(device)).last_hidden_state
                    seq=model.visual.trunk.forward_features(torch.stack(images).to(device))
                    if seq.shape[1:]!=(197,768): raise ValueError("ViT 结构变化")
                    patch=seq[:,model.visual.trunk.num_prefix_tokens:]
                    pt=F.normalize(model.text.proj(hidden),dim=-1).cpu().numpy()
                    pv=F.normalize(model.visual.head(patch),dim=-1).cpu().numpy()
                    rt=F.normalize(hidden,dim=-1).cpu().numpy(); rv=F.normalize(patch,dim=-1).cpu().numpy()
                for i,row in enumerate(batch):
                    mask=masks[i].numpy(); key=self.key(row)
                    if not mask.any(): raise ValueError("图注无有效 Token")
                    item={"key":np.array(key),"id":np.array(row["id"]),"text":pt[i,mask],"patch":pv[i],
                          "raw_text":rt[i,mask],"raw_patch":rv[i],"tokens":np.array(tokens[i])[mask],
                          "offsets":encoded["offset_mapping"][i].numpy()[mask]}
                    atomic_npz(self.root / f"{key}.npz",**item); result[row["id"]]=item
                print(f"真实局部编码 {min(start+batch_size,len(pending))}/{len(pending)}",flush=True)
        return [result[r["id"]] for r in rows]
