"""Validation-only 可行性门禁；本脚本不读取 Test。"""
import json
from time import perf_counter
import numpy as np
import torch
from meddeep.config import configure_runtime,load_config,ROOT
configure_runtime()
from meddeep.features import load_bundle
from meddeep.models.local_features import LocalFeatureStore
from meddeep.retrieval.late_interaction import interaction,rerank
from meddeep.storage import atomic_json,atomic_npz,digest


def ranks(order):
    return (order==np.arange(len(order))[:,None]).argmax(1)+1


def metrics(r):
    return {**{f"recall@{k}":float(np.mean(r<=k)) for k in [1,5,10]},"mrr":float(np.mean(1/r))}


def bootstrap(r,base,seed=42,repeats=2000):
    rng=np.random.default_rng(seed)
    values={**{f"recall@{k}":(r<=k).astype(float)-(base<=k) for k in [1,5,10]},"mrr":1/r-1/base}
    draws={name:[] for name in values}
    for _ in range(repeats):
        indices=rng.integers(0,len(r),len(r))
        for name,v in values.items(): draws[name].append(v[indices].mean())
    return {name:{"delta":float(v.mean()),"ci95":np.percentile(draws[name],[2.5,97.5]).tolist()} for name,v in values.items()}


def main():
    cfg=load_config('configs/phase2.yaml'); cfg['dataset']['split']='validation'
    settings=json.loads((ROOT/'configs/phase3a.json').read_text())
    if settings['split']!='validation': raise ValueError('本轮门禁只允许 Validation')
    out=ROOT/'outputs/phase3a'; out.mkdir(parents=True,exist_ok=True)
    rows,images,texts,sig=load_bundle(cfg)
    key=digest({'manifest':digest(rows),'model':sig,'settings':settings,'score_version':'maxsim-bidirectional-v1'})
    score_file=out/'validation_scores.npz'
    if score_file.exists():
        with np.load(score_file,allow_pickle=False) as f:
            if str(f['key'])!=key: raise ValueError('评价配置变化，请用新实验输出目录')
            local_t,local_i,raw_t,raw_i=[f[x].copy() for x in ['local_t','local_i','raw_t','raw_i']]
    else:
        store=LocalFeatureStore(cfg); features=store.get_many(rows)
        device=torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        # 释放编码器，避免评估阶段同时占用 ViT/BERT 显存。
        store.encoder=None
        if device.type=='cuda': torch.cuda.empty_cache()
        matrices=[]; start=perf_counter()
        for prefix in ['', 'raw_']:
            patches=torch.tensor(np.stack([f[prefix+'patch'] for f in features]),device=device)
            st=np.zeros((len(rows),len(rows)),np.float32); si=np.zeros_like(st)
            for i,feature in enumerate(features):
                q=torch.tensor(feature[prefix+'text'][None],device=device)
                mask=torch.ones(q.shape[:2],device=device,dtype=torch.bool)
                for offset in range(0,len(rows),32):
                    with torch.inference_mode(): result=interaction(q,patches[offset:offset+32],mask)
                    st[i,offset:offset+32]=result['text_to_image'].cpu().numpy()
                    si[i,offset:offset+32]=result['image_to_text'].cpu().numpy()
                if i%100==0: print(f'{prefix or "projected"} 全候选匹配 {i}/{len(rows)}',flush=True)
            matrices.extend([st,si.T]); del patches
        local_t,local_i,raw_t,raw_i=matrices
        atomic_npz(score_file,key=np.array(key),ids=np.array([r['id'] for r in rows]),local_t=local_t,local_i=local_i,raw_t=raw_t,raw_i=raw_i)
        atomic_json(out/'score_timing.json',{'seconds':perf_counter()-start,'device':str(device),'scope':'full pairwise projected and raw local scoring; excludes extraction'})
    global_t=texts@images.T
    methods={}; baselines={}; allranks={}; cases=[]
    for direction,g,l,raw in [('text_to_image',global_t,local_t,raw_t),('image_to_text',global_t.T,local_i,raw_i)]:
        base=ranks(np.argsort(-g,axis=1,kind='stable')); baselines[direction]=base
        orders={'global':np.argsort(-g,axis=1,kind='stable'),'local_full':np.argsort(-l,axis=1,kind='stable'),
                'raw768_diagnostic':np.argsort(-raw,axis=1,kind='stable')}
        for k in settings['candidate_counts']:
            for alpha in settings['alphas']: orders[f'k{k}_a{alpha}']=rerank(g,l,k,alpha)
        methods[direction]={}; allranks[direction]={}
        for name,order in orders.items():
            r=ranks(order); allranks[direction][name]=r
            methods[direction][name]={'metrics':metrics(r),'paired_bootstrap':bootstrap(r,base,repeats=settings['bootstrap_repeats']),'ranks':r.tolist()}
        for name in ['local_full','k50_a0.5']:
            r=allranks[direction][name]
            for category,where in [('improved',r<base),('worse',r>base),('unchanged_failure',(r==base)&(r>1))]:
                indices=np.flatnonzero(where)
                cases.append({'direction':direction,'method':name,'category':category,'count':len(indices),
                    'examples':[{'query_id':rows[i]['id'],'caption':rows[i]['caption'],'global_rank':int(base[i]),'local_rank':int(r[i]),
                                 'top_ids':[rows[j]['id'] for j in orders[name][i,:5]]} for i in indices[:3]]})
    names=[n for n in allranks['text_to_image'] if n.startswith('k') and not n.endswith('_a1.0')]
    best=max(names,key=lambda n:(sum(methods[d][n]['metrics']['recall@1'] for d in methods),sum(methods[d][n]['metrics']['mrr'] for d in methods)))
    gate=all(methods[d][best]['paired_bootstrap'][m]['ci95'][0]>0 for d in methods for m in ['recall@1','mrr'])
    from scipy.stats import spearmanr,mannwhitneyu
    rng=np.random.default_rng(settings['seed']); wrong=(np.arange(len(rows))+rng.integers(1,len(rows),len(rows)))%len(rows)
    distributions={}
    for direction,g,l in [('text_to_image',global_t,local_t),('image_to_text',global_t.T,local_i)]:
        paired=l.diagonal(); random=l[np.arange(len(rows)),wrong]
        distributions[direction]={'paired_mean':float(paired.mean()),'random_mean':float(random.mean()),
            'paired_quantiles':np.percentile(paired,[5,50,95]).tolist(),'random_quantiles':np.percentile(random,[5,50,95]).tolist(),
            'paired_vs_random_auc':float(mannwhitneyu(paired,random).statistic/len(rows)**2),
            'global_local_spearman':float(spearmanr(g.ravel(),l.ravel()).statistic)}
    atomic_json(out/'validation_results.json',{'settings':settings,'manifest_digest':digest(rows),'model_signature':sig,'count':len(rows),
        'methods':methods,'best_nontrivial_fusion':best,'passed_value_gate':gate,'test_evaluated':False,
        'distributions':distributions,'limitations':['bootstrap is query-level, not patient-cluster; multiple grid comparisons and selection optimism',
        'pretrained global projection extrapolation is not region-supervised local alignment','no localization ground truth used'],
        'decision':'eligible for separately locked final evaluation' if gate else 'STOP: Test stays sealed; no local training or complexity expansion'})
    atomic_json(out/'cases.json',cases)
    print(json.dumps({'best':best,'gate':gate,'distributions':distributions,
        'summary':{d:{n:v['metrics'] for n,v in entries.items()} for d,entries in methods.items()}},indent=2))

if __name__=='__main__': main()
