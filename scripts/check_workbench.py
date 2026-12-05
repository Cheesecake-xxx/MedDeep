"""在真实32对库运行 CPU/CUDA 产品路径，不访问正式 Test。"""
import argparse,json,time
import numpy as np
import torch
from meddeep.config import ROOT,configure_runtime
from meddeep.storage import file_sha256
from meddeep.workspace import Workspace


def main():
    configure_runtime(); parser=argparse.ArgumentParser(); parser.add_argument('--device',choices=['cpu','cuda'],default='cpu'); args=parser.parse_args()
    protected=[ROOT/'indexes/base/train/features.npz',*list((ROOT/'checkpoints/phase2').glob('*/*.pt'))]
    before={str(p.relative_to(ROOT)):file_sha256(p) for p in protected}
    start=time.perf_counter(); ws=Workspace(args.device); image=ws.base.records[0]['id']; text='No pleural effusion or pneumothorax.'
    cases=[]
    for name in ['frozen','infonce','hard']:
        for mode in ['text_to_image','image_to_text','image_to_image','image_text_to_image']:
            r=ws.search(name,mode,text,image,3)
            assert len(r['results'])==3 and all(np.isfinite(x['score']) for x in r['results'])
            cases.append({'model':name,'mode':mode,'ids':[x['id'] for x in r['results']],'scores':[x['score'] for x in r['results']]})
    for mode in ['text_to_image','image_to_text']:
        r=ws.compare(mode,text,image,3,10,.75)
        cases.append({'mode':mode,'comparison':{name:[{'id':x['id'],'global_score':x['global_score'],'local_score':x['local_score']} for x in entries] for name,entries in r.items()}})
    inspection=ws.inspect(image,text)
    assert 'no' in inspection['query']['tokens'] and inspection['matrix'].shape[1]==196
    after={str(p.relative_to(ROOT)):file_sha256(p) for p in protected}; assert before==after
    out=ROOT/'outputs/phase3a5'; out.mkdir(parents=True,exist_ok=True)
    (out/f'{args.device}_smoke.json').write_text(json.dumps({'device':args.device,'gpu':torch.cuda.get_device_name(0) if args.device=='cuda' else None,
        'seconds':time.perf_counter()-start,'base_parameters':sum(p.numel() for p in ws.base.encoder.model.parameters()),
        'candidate_count':len(ws.base.records),'cases':cases,'protected_hashes':after,'protected_unchanged':True,
        'matrix_shape':list(inspection['matrix'].shape),'tokens':inspection['query']['tokens'].tolist()},ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'device':args.device,'cases':len(cases),'seconds':time.perf_counter()-start,'passed':True}))


if __name__=='__main__': main()
