"""统一产品层：复用全局模型，不改变旧检索服务及索引。"""
from collections import OrderedDict
import numpy as np
import re
import torch
from meddeep.config import ROOT,load_config
from meddeep.features import extract_features
from meddeep.models.biomedclip import model_signature
from meddeep.models.local_features import LocalFeatureStore
from meddeep.retrieval.service import RetrievalService
from meddeep.retrieval.index import ExactIndex
from meddeep.retrieval.late_interaction import interaction


def infer_modality(caption: str) -> str:
    """仅从图注显式术语推断；混合或未提及标为unknown，非人工标注。"""
    value=caption.lower()
    patterns={'ct':r'\b(ct|computed tomography)\b','mri':r'\b(mri|magnetic resonance)\b',
              'xray':r'\b(x[ -]?ray|radiograph|chest radiography)\b','ultrasound':r'\b(ultrasound|sonograph|ultrasonograph)\w*'}
    hits=[key for key,pattern in patterns.items() if re.search(pattern,value)]
    return hits[0] if len(hits)==1 else 'unknown'


class Workspace:
    def __init__(self,device: str='cpu',library: str='demo',modality: str='all'):
        if library not in {'demo','standard','extended'}: raise ValueError('未知检索库')
        self.library=library; self.modality=modality
        if modality not in {'all','ct','mri','xray','ultrasound'}: raise ValueError('未知影像类型')
        self.cfg=load_config('configs/smoke.yaml' if library=='demo' else 'configs/phase2.yaml'); self.cfg['model']['device']=device
        if library!='demo':
            signature=model_signature(self.cfg,verify=False)
            self.cfg['paths']['features']=ROOT/'indexes/product_library'/signature
            if not (self.cfg['paths']['features']/'train/features.npz').exists():
                raise FileNotFoundError('当前环境的独立产品缓存未准备；请先执行产品缓存审计和构建。')
        signature=model_signature(self.cfg,verify=False)
        with np.load(self.cfg['paths']['features']/'train/features.npz',allow_pickle=False) as bundle:
            same=str(bundle['model_signature'])==signature
        if not same:
            self.cfg['paths']['features']=ROOT/'indexes/workbench'/signature[:16]
            if not (self.cfg['paths']['features']/'train/features.npz').exists(): extract_features(self.cfg)
        self.base=RetrievalService(self.cfg)
        self._scope(self.base)
        self.local=LocalFeatureStore(self.cfg)
        self.models={'frozen':self.base}; self.memory=OrderedDict(); self.queries=OrderedDict()

    def _scope(self,service):
        if self.library=='standard': positions=np.sort(np.random.default_rng(42).choice(len(service.records),size=1000,replace=False))
        else: positions=np.arange(len(service.records))
        if self.modality!='all': positions=np.asarray([i for i in positions if infer_modality(service.records[i]['caption'])==self.modality],dtype=int)
        if not len(positions): raise ValueError('当前库未找到符合该图像类型的推断样本。')
        if self.library!='standard' and self.modality=='all': return
        service.records=[service.records[i] for i in positions]
        service.image_features=service.image_features[positions];service.text_features=service.text_features[positions]
        ids=[row['id'] for row in service.records]
        service.id_to_position={sample_id:i for i,sample_id in enumerate(ids)}
        service.images=ExactIndex(service.image_features,ids,self.cfg['retrieval']['backend'])
        service.texts=ExactIndex(service.text_features,ids,self.cfg['retrieval']['backend'])

    def model(self,name: str) -> RetrievalService:
        if name not in self.models:
            path=ROOT/'checkpoints/phase2'/name/'best.pt'
            self.models[name]=RetrievalService(self.cfg,path)
            self._scope(self.models[name])
        result=self.models[name]
        if self.base.encoder is not None: result.encoder=self.base.encoder
        return result

    def search(self,name: str,mode: str,text: str='',image_id: str|None=None,k: int=5,text_weight: float=.5) -> dict:
        service=self.model(name)
        result=service.search(mode,text,image_id,k,text_weight)
        # 首次请求也可能选择训练头；仍只保留一套冻结大编码器。
        if self.base.encoder is None and service.encoder is not None:
            self.base.encoder=service.encoder
        return result

    def features(self,rows: list[dict]) -> list[dict]:
        missing=[r for r in rows if r['id'] not in self.memory]
        if self.base.encoder is not None: self.local.encoder=self.base.encoder
        if missing:
            self.memory.update({r['id']:f for r,f in zip(missing,self.local.get_many(missing))})
        if self.base.encoder is None and self.local.encoder is not None: self.base.encoder=self.local.encoder
        result=[self.memory[r['id']] for r in rows]
        for row in rows: self.memory.move_to_end(row['id'])
        while len(self.memory)>128: self.memory.popitem(last=False)
        return result

    def query(self,text: str) -> dict:
        if text not in self.queries:
            if self.base.encoder is not None: self.local.encoder=self.base.encoder
            self.queries[text]=self.local.encode_query(text)
            if self.base.encoder is None: self.base.encoder=self.local.encoder
            if len(self.queries)>64: self.queries.popitem(last=False)
        return self.queries[text]

    def compare(self,mode: str,text: str,image_id: str,k: int=5,candidates: int=10,alpha: float=.75) -> dict:
        if not 0<=alpha<=1 or k<1 or candidates<1: raise ValueError('无效的融合权重或候选数')
        if mode not in {'text_to_image','image_to_text'}:
            raise ValueError('Local MaxSim 只定义了双向图文匹配；以图搜图请用 Global')
        global_result=self.base.search(mode,text,image_id,len(self.base.records))
        rows=[self.base.records[self.base.id_to_position[r['id']]] for r in global_result['results']]
        if self.library!='demo': rows=rows[:max(k,candidates)]
        features=self.features(rows); device=self.base.encoder.device if self.base.encoder else torch.device(self.cfg['model']['device'])
        if mode=='text_to_image':
            q=torch.tensor(self.query(text)['text'][None],device=device)
            patches=torch.tensor(np.stack([f['patch'] for f in features]),device=device)
            with torch.inference_mode(): local=interaction(q,patches,torch.ones(q.shape[:2],dtype=torch.bool,device=device))['text_to_image'].cpu().numpy()
        else:
            row=self.base.records[self.base.id_to_position[image_id]]
            patch=torch.tensor(self.features([row])[0]['patch'][None],device=device)
            longest=max(len(f['text']) for f in features)
            q=torch.zeros(len(features),longest,512,device=device); mask=torch.zeros(len(features),longest,dtype=torch.bool,device=device)
            for i,f in enumerate(features): q[i,:len(f['text'])]=torch.tensor(f['text'],device=device); mask[i,:len(f['text'])]=True
            with torch.inference_mode(): local=interaction(q,patch,mask)['image_to_text'].cpu().numpy()
        result=[{**r,'global_rank':r['rank'],'global_score':r['score'],'local_score':float(score)} for r,score in zip(global_result['results'][:len(rows)],local)]
        local_order=np.argsort(-local,kind='stable')
        candidate=result[:min(candidates,len(result))]
        fusion=np.array([alpha*r['global_score']+(1-alpha)*r['local_score'] for r in candidate])
        order=np.argsort(-fusion,kind='stable')
        def ranked(items): return [{**r,'rank':i+1,'rank_change':r['global_rank']-i-1} for i,r in enumerate(items[:k])]
        return {'Global Retrieval':ranked(result) if self.library=='demo' else global_result['results'][:k],'Local MaxSim':ranked([result[i] for i in local_order]),
                'Global + Local':ranked([{**candidate[i],'fusion_score':float(fusion[i])} for i in order])}

    def inspect(self,image_id: str,text: str) -> dict:
        row=self.base.records[self.base.id_to_position[image_id]]
        feature=self.features([row])[0]; query=self.query(text)
        with torch.inference_mode():
            q=torch.tensor(query['text'][None]); patch=torch.tensor(feature['patch'][None])
            result=interaction(q,patch,torch.ones(q.shape[:2],dtype=torch.bool))
        global_query=self.base._text_query(text)
        return {'row':row,'query':query,'matrix':result['matrix'][0].numpy(),
                'token_best_patch':result['token_best_patch'][0].numpy(),'patch_best_token':result['patch_best_token'][0].numpy(),
                'global_score':float(global_query@self.base.image_features[self.base.id_to_position[image_id]]),
                'local_score':result['text_to_image'].item(),'reverse_local_score':result['image_to_text'].item()}
