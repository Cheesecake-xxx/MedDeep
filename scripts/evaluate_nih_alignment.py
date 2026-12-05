"""方法固定后一次独立患者Test；只评价响应，不伪造预测框IoU。"""
import json,time
from collections import defaultdict
import numpy as np
import torch
from torch.nn import functional as F
from meddeep.config import ROOT,configure_runtime
from meddeep.grounding import settings,LocalAlignment,patch_coverage,localization_metrics
from meddeep.grounding_features import GroundingStore
from meddeep.storage import atomic_json,atomic_npz,file_sha256


def aggregate(rows:list[dict]) -> dict:
    keys=['pointing','mass_in_box_union','box_area_fraction','top20_region_coverage']
    result={'count':len(rows),**{k:float(np.mean([r[k] for r in rows])) for k in keys}}
    result['mass_gain_over_uniform']=result['mass_in_box_union']-result['box_area_fraction']
    return result


def main():
    configure_runtime(); torch.set_num_threads(4); cfg=settings(); root=ROOT/'outputs/phase3b'; checkpoint=ROOT/'checkpoints/phase3b/alignment/best.pt'
    sha=file_sha256(checkpoint); split=json.loads((ROOT/'data/phase3b/splits.json').read_text(encoding='utf-8'))
    if (root/'evaluation.json').exists():
        result=json.loads((root/'evaluation.json').read_text(encoding='utf-8'))
        if result['checkpoint_sha256']!=sha: raise RuntimeError('Test已评价，不允许换模型重测')
        print('已完成此锁定模型评价，读取原有evaluation.json；不重测Test'); return
    device='cuda' if torch.cuda.is_available() else 'cpu'; store=GroundingStore(device)
    state=torch.load(checkpoint,map_location=device,weights_only=False)
    if state['contract']['smoke'] or state['contract']['settings']!=cfg or state['contract']['sample_digest']!=split['sample_digest'] or state['contract']['base_identity']!=store.base_identity:
        raise ValueError('评价模型/数据/基础模型契约不符')
    protocol={'checkpoint_sha256':sha,'config':cfg,'sample_digest':split['sample_digest'],'selection':'best validation CE; no test selection',
        'metrics':{'pointing':'peak patch center inverse mapped into any same-concept original bbox',
                   'mass_in_box_union':'sum spatial softmax probability times union box area fraction per patch',
                   'top20_region_coverage':'union bbox area covered by highest 40/196 patches divided by total box area'},
        'prediction':'spatial response; no predicted boxes and no bbox IoU',
        'test_ids':[r['image_id'] for r in split['records'] if r['split']=='test']}
    atomic_json(root/'evaluation_protocol.json',protocol)
    model=LocalAlignment(cfg).to(device).eval(); model.load_state_dict(state['model']); started=time.perf_counter(); result={}; samples_by_split={}
    scores_by_split={}
    text=store.texts(); concepts={c:i for i,c in enumerate(text['concepts'])}
    records={r['image_id']:r for r in split['records']}
    for name in ['validation','test']:
        samples=[s for s in split['samples'] if s['split']==name]; samples_by_split[name]=samples
        images=sorted({s['image_id'] for s in samples}); features=store.get_images([records[i] for i in images]); cached=dict(zip(images,features))
        values=defaultdict(list); outputs=defaultdict(list); allcoverage=[]
        for start in range(0,len(samples),cfg['batch_size']):
            batch=samples[start:start+cfg['batch_size']]; labels=[concepts[s['concept']] for s in batch]
            hidden=torch.tensor(np.stack([cached[s['image_id']]['hidden'] for s in batch]),dtype=torch.float32,device=device)
            q=torch.tensor(text['hidden'][labels],device=device); mask=torch.tensor(text['mask'][labels],device=device)
            with torch.inference_mode():
                trained=model(q,hidden,mask)['scores'].cpu().numpy()
                pt=F.normalize(torch.tensor(text['pretrained'][labels],device=device),dim=-1)
                pv=F.normalize(torch.tensor(np.stack([cached[s['image_id']]['pretrained'] for s in batch]),dtype=torch.float32,device=device),dim=-1)
                matrix=torch.einsum('bld,bnd->bln',pt,pv)
                original=((matrix*mask[:,:,None]).sum(1)/mask.sum(1,keepdim=True)).cpu().numpy()
            for s,a,b in zip(batch,original,trained):
                coverage=patch_coverage(s['boxes'],s['width'],s['height']); allcoverage.append(coverage)
                for label,response in [('phase3a_pretrained',a),('phase3b_supervised',b)]:
                    m=localization_metrics(response,coverage,s['boxes'],s['width'],s['height'],cfg['temperature'])
                    values[label].append({'image_id':s['image_id'],'concept':s['concept'],'patient_id':s['patient_id'],**m})
                    outputs[label].append(response)
        center=[float(any(b[0]<=s['width']/2<=b[0]+b[2] and b[1]<=s['height']/2<=b[1]+b[3] for b in s['boxes'])) for s in samples]
        result[name]={'methods':{label:{'overall':aggregate(items),'per_concept':{c:aggregate([r for r in items if r['concept']==c]) for c in cfg['prompts']},'queries':items} for label,items in values.items()},
            'center_pointing':float(np.mean(center)),'images':len(images),'patients':len({s['patient_id'] for s in samples})}
        atomic_npz(root/f'{name}_responses.npz',**{k:np.stack(v) for k,v in outputs.items()},coverage=np.stack(allcoverage),
            image_ids=np.array([s['image_id'] for s in samples]),concepts=np.array([s['concept'] for s in samples]))
        scores_by_split[name]=outputs
    a=result['test']['methods']['phase3a_pretrained']['queries']; b=result['test']['methods']['phase3b_supervised']['queries']
    cases={}
    for tag,predicate in [('improved',lambda x,y:x['pointing']==0 and y['pointing']==1),('failed',lambda x,y:y['pointing']==0),('regressed',lambda x,y:x['pointing']==1 and y['pointing']==0)]:
        cases[tag]=[{'baseline':x,'trained':y} for x,y in zip(a,b) if predicate(x,y)][:3]
    atomic_json(root/'cases.json',cases)
    atomic_json(root/'evaluation.json',{'checkpoint_sha256':sha,'best_epoch':state['best_epoch'],'device':device,
        'seconds':time.perf_counter()-started,'protocol':protocol,'results':result,'source_protocol_warning':cfg['protocol']})
    print(json.dumps({s:{m:r['overall'] for m,r in result[s]['methods'].items()} for s in result},ensure_ascii=False))


if __name__=='__main__': main()
