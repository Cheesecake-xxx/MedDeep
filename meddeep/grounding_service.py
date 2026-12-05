"""医学概念引导的响应查看；仅支持训练协议中的八类，不替代全局检索。"""
import json
from collections import OrderedDict
import numpy as np
import torch
from torch.nn import functional as F
from meddeep.config import ROOT
from meddeep.grounding import LocalAlignment,patch_coverage,localization_metrics,settings
from meddeep.grounding_features import GroundingStore
from meddeep.storage import file_sha256


class GroundingService:
    def __init__(self,device:str='cpu',encoder=None):
        self.store=GroundingStore(device,encoder); self.device=torch.device(device)
        checkpoint=ROOT/'checkpoints/phase3b/alignment/best.pt'
        state=torch.load(checkpoint,map_location=self.device,weights_only=False); self.config=state['contract']['settings']
        if self.config!=settings(): raise ValueError('当前概念/预处理/模型配置与训练协议不一致')
        if state['contract']['base_identity']!=self.store.base_identity or state['contract']['smoke']: raise ValueError('局部模型基础权重身份不一致')
        self.sha=file_sha256(checkpoint); self.model=LocalAlignment(self.config).to(self.device).eval(); self.model.load_state_dict(state['model'])
        split=json.loads((ROOT/'data/phase3b/splits.json').read_text(encoding='utf-8'))
        if state['contract']['sample_digest']!=split['sample_digest']: raise ValueError('区域数据划分已变化')
        self.records={r['image_id']:r for r in split['records']}; self.texts=None; self.memory=OrderedDict(); self.responses=OrderedDict()

    def inspect(self,image_id:str,concept:str) -> dict:
        if concept not in self.config['prompts']: raise ValueError('仅支持训练过的八个类别提示，不支持可靠的任意自由短语定位')
        key=(image_id,concept)
        if key in self.responses: return self.responses[key]
        row=self.records[image_id]
        if image_id not in self.memory:
            self.memory[image_id]=self.store.get_images([row])[0]
            if len(self.memory)>32: self.memory.popitem(last=False)
        feature=self.memory[image_id]
        if self.texts is None: self.texts=self.store.texts()
        index=self.texts['concepts'].tolist().index(concept); mask=torch.tensor(self.texts['mask'][index:index+1],device=self.device)
        with torch.inference_mode():
            q=torch.tensor(self.texts['hidden'][index:index+1],device=self.device)
            patch=torch.tensor(feature['hidden'][None],dtype=torch.float32,device=self.device)
            trained=self.model(q,patch,mask)
            pt=F.normalize(torch.tensor(self.texts['pretrained'][index:index+1],device=self.device),dim=-1)
            pv=F.normalize(torch.tensor(feature['pretrained'][None],dtype=torch.float32,device=self.device),dim=-1)
            original=torch.einsum('bld,bnd->bln',pt,pv)[0][mask[0]].cpu().numpy()
        valid=mask[0].cpu().numpy(); trained_matrix=trained['matrix'][0][mask[0]].cpu().numpy()
        boxes=[b['bbox'] for b in row['bboxes'] if b['label']==concept]
        coverage=patch_coverage(boxes,row['width'],row['height'])
        result={'row':row,'concept':concept,'prompt':self.config['prompts'][concept],'tokens':self.texts['tokens'][index][valid],
            'baseline_matrix':original,'trained_matrix':trained_matrix,'baseline_scores':original.mean(0),
            'trained_scores':trained['scores'][0].cpu().numpy(),'boxes':boxes,'coverage':coverage,
            'checkpoint_sha256':self.sha}
        if boxes:
            result['metrics']={name:localization_metrics(result[field],coverage,boxes,row['width'],row['height'])
                for name,field in [('phase3a','baseline_scores'),('phase3b','trained_scores')]}
        self.responses[key]=result
        if len(self.responses)>64: self.responses.popitem(last=False)
        return result
