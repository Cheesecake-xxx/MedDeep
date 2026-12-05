"""独立区域缓存：保留真实768隐藏态及未训练512投影对照，绝不覆盖旧缓存。"""
import json
import numpy as np
import torch
from PIL import Image
from torch.nn import functional as F
from meddeep.config import ROOT,load_config
from meddeep.models.biomedclip import BiomedCLIPEncoder,model_signature
from meddeep.storage import digest,file_sha256,atomic_npz,atomic_json
from meddeep.grounding import settings
from scripts.audit_local_features import meaningful_token


class GroundingStore:
    def __init__(self,device:str='cpu',encoder=None):
        self.cfg=load_config(); self.cfg['model']['device']=device; self.device=device; self.encoder=encoder
        self.base_identity=digest(json.loads((self.cfg['paths']['model']/'provenance.json').read_text(encoding='utf-8')))
        self.signature=model_signature(self.cfg,verify=False)
        self.root=ROOT/'indexes/phase3b'/self.signature[:16]; self.memory={}

    def load_encoder(self):
        if self.encoder is None: self.encoder=BiomedCLIPEncoder(self.cfg)
        return self.encoder

    def key(self,row:dict) -> str:
        return digest({'image_sha':row['image_sha256'],'model_signature':self.signature,'extract':'postnorm-768-raw-f16-and-pretrained-512-f16-v1'})

    def image_path(self,row:dict): return self.root/'images'/(self.key(row)+'.npz')

    def get_images(self,rows:list[dict],batch_size:int=16) -> list[dict]:
        pending=[]; result={}
        for r in rows:
            try:
                with np.load(self.image_path(r),allow_pickle=False) as f:
                    if str(f['key'])!=self.key(r) or f['hidden'].shape!=(196,768) or not np.isfinite(f['hidden']).all(): raise ValueError('区域缓存失配')
                    result[r['image_id']]={k:f[k] for k in f.files}
            except (OSError,ValueError,KeyError): pending.append(r)
        if pending:
            enc=self.load_encoder()
            for start in range(0,len(pending),batch_size):
                batch=pending[start:start+batch_size]; inputs=[]
                for r in batch:
                    path=ROOT/'data/phase3b'/r['image_path']
                    if file_sha256(path)!=r['image_sha256']: raise ValueError('区域图像哈希变化')
                    with Image.open(path) as image: inputs.append(enc.preprocess(image.convert('RGB')))
                with torch.inference_mode():
                    sequence=enc.model.visual.trunk.forward_features(torch.stack(inputs).to(enc.device))
                    if sequence.shape[1:]!=(197,768): raise ValueError('实际ViT结构改变')
                    raw=sequence[:,enc.model.visual.trunk.num_prefix_tokens:]
                    projected=F.normalize(enc.model.visual.head(raw),dim=-1)
                for i,r in enumerate(batch):
                    value={'key':np.array(self.key(r)),'hidden':raw[i].cpu().numpy().astype(np.float16),
                        'pretrained':projected[i].cpu().numpy().astype(np.float16)}
                    atomic_npz(self.image_path(r),**value); result[r['image_id']]=value
                print(f'NIH冻结图像特征 {min(start+batch_size,len(pending))}/{len(pending)}',flush=True)
        return [result[r['image_id']] for r in rows]

    def texts(self) -> dict:
        cfg=settings(); concepts=sorted(cfg['prompts']); key=digest({'prompts':cfg['prompts'],'signature':self.signature,'text':'raw-768-and-pretrained-512-v1'})
        path=self.root/'texts'/f'{key}.npz'
        if path.exists():
            with np.load(path,allow_pickle=False) as f:
                if str(f['key'])!=key: raise ValueError('文本缓存键错误')
                return {k:f[k] for k in f.files}
        enc=self.load_encoder()
        from transformers import AutoTokenizer
        tokenizer=AutoTokenizer.from_pretrained(str(self.cfg['paths']['model']),local_files_only=True)
        e=tokenizer([cfg['prompts'][c] for c in concepts],padding=True,return_special_tokens_mask=True,return_offsets_mapping=True,return_tensors='pt')
        tokens=[tokenizer.convert_ids_to_tokens(ids.tolist()) for ids in e['input_ids']]
        mask=e['attention_mask'].bool() & ~e['special_tokens_mask'].bool() & torch.tensor([[meaningful_token(t) for t in row] for row in tokens])
        with torch.inference_mode():
            raw=enc.model.text.transformer(input_ids=e['input_ids'].to(enc.device),attention_mask=e['attention_mask'].to(enc.device)).last_hidden_state
            projected=F.normalize(enc.model.text.proj(raw),dim=-1)
        result={'key':np.array(key),'concepts':np.array(concepts),'hidden':raw.cpu().numpy(),'pretrained':projected.cpu().numpy(),
            'mask':mask.numpy(),'tokens':np.array(tokens),'offsets':e['offset_mapping'].numpy()}
        atomic_npz(path,**result); return result
