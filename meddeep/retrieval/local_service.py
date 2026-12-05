import numpy as np
import torch
from meddeep.retrieval.service import RetrievalService
from meddeep.retrieval.late_interaction import interaction
from meddeep.models.local_features import LocalFeatureStore


class TwoStageRetrieval:
    """原始 Global 召回 + 未训练局部投影 MaxSim；不修改原始索引。"""
    def __init__(self,cfg: dict):
        self.global_service=RetrievalService(cfg)
        self.store=LocalFeatureStore(cfg)

    def search(self,mode: str,text='',image_id=None,candidates=50,alpha=.75,k=5):
        if mode not in {'text_to_image','image_to_text'} or not 0<=alpha<=1:
            raise ValueError('仅支持双向图文检索；融合权重需在 [0,1]')
        result=self.global_service.search(mode,text,image_id,candidates)
        if self.global_service.encoder is not None: self.store.encoder=self.global_service.encoder
        canonical=[self.global_service.records[self.global_service.id_to_position[r['id']]] for r in result['results']]
        features=self.store.get_many(canonical)
        if mode=='text_to_image':
            query=self.store.encode_query(text)['text']
            patches=np.stack([f['patch'] for f in features])
            q=torch.tensor(query[None]); mask=torch.ones(q.shape[:2],dtype=torch.bool)
            with torch.inference_mode(): local=interaction(q,torch.tensor(patches),mask)['text_to_image'].numpy()
        else:
            row=self.global_service.records[self.global_service.id_to_position[image_id]]
            patch=torch.tensor(self.store.get_many([row])[0]['patch'][None])
            local=[]
            for feature in features:
                q=torch.tensor(feature['text'][None]); mask=torch.ones(q.shape[:2],dtype=torch.bool)
                with torch.inference_mode(): local.append(interaction(q,patch,mask)['image_to_text'].item())
            local=np.asarray(local)
        results=[{**r,'global_rank':r['rank'],'global_score':r['score'],'local_score':float(s),
                  'fused_score':float(alpha*r['score']+(1-alpha)*s)} for r,s in zip(result['results'],local)]
        order=np.argsort(-np.asarray([r['fused_score'] for r in results]),kind='stable')
        return {'global':results[:k],'reranked':[results[int(i)] for i in order[:k]],
                'local_within_candidates':sorted(results,key=lambda r:-r['local_score'])[:k],
                'alpha':alpha,'candidate_count':len(results),'not_grounding':True}
