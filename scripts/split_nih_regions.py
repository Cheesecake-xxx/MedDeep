"""固定种子患者级近似分层，仅看标注类别，不读取模型分数。"""
import json
from collections import Counter,defaultdict
import numpy as np
from meddeep.config import ROOT
from meddeep.storage import atomic_json,digest,file_sha256
from meddeep.data.regions import patient_split_check,validate_box
from meddeep.grounding import settings,patch_coverage


def main():
    root=ROOT/'data/phase3b'; cfg=settings(); records=json.loads((root/'records.json').read_text(encoding='utf-8'))
    if (root/'splits.json').exists(): raise RuntimeError('划分已冻结，不覆盖；如需复核读取既有清单')
    assert file_sha256(root/'metadata/BBox_List_2017.csv')==file_sha256(root/'metadata/official_BBox_List_2017.csv')
    patients=defaultdict(list)
    for record in records:
        if file_sha256(root/record['image_path'])!=record['image_sha256']: raise ValueError('图像内容变化')
        for box in record['bboxes']: validate_box(box['bbox'],record['width'],record['height'])
        patients[record['patient_id']].append(record)
    classes=sorted(cfg['prompts']); names=sorted(patients); rng=np.random.default_rng(cfg['seed'])
    vectors=np.array([[sum(any(b['label']==c for b in r['bboxes']) for r in patients[p]) for c in classes] for p in names])
    # 稀有类别患者优先；仅依赖公开区域元数据，随机数用于确定性平局。
    totals=vectors.sum(0); jitter=rng.random(len(names))
    order=sorted(range(len(names)),key=lambda i:(min(totals[vectors[i]>0]),jitter[i]))
    capacity=np.array([round(len(names)*.7),round(len(names)*.15),0]); capacity[2]=len(names)-capacity[:2].sum()
    targets=np.asarray(cfg['split_fractions'])[:,None]*totals[None]
    counts=np.zeros((3,len(classes))); used=np.zeros(3,int); assigned={}
    for i in order:
        positive=vectors[i]>0
        score=((targets[:,positive]-counts[:,positive])/np.maximum(targets[:,positive],1)).mean(1)
        score+=.15*(capacity-used)/np.maximum(capacity,1); score[used>=capacity]=-np.inf
        split=int(np.argmax(score)); used[split]+=1; counts[split]+=vectors[i]; assigned[names[i]]=['train','validation','test'][split]
    samples=[]; hashes={}
    for r in records:
        r['split']=assigned[r['patient_id']]
        if r['image_sha256'] in hashes and hashes[r['image_sha256']]!=r['split']: raise ValueError('跨划分重复图像')
        hashes[r['image_sha256']]=r['split']
        grouped=defaultdict(list)
        for b in r['bboxes']: grouped[b['label']].append(b['bbox'])
        for concept,boxes in sorted(grouped.items()):
            if concept not in cfg['prompts']: raise ValueError('不支持类别')
            coverage=patch_coverage(boxes,r['width'],r['height'])
            if coverage.sum()<=0: raise ValueError('区域完全裁剪，不可训练')
            samples.append({'image_id':r['image_id'],'patient_id':r['patient_id'],'split':r['split'],
                'concept':concept,'prompt':cfg['prompts'][concept],'boxes':boxes,'width':r['width'],'height':r['height']})
    check=patient_split_check(records)
    summary={s:{'patients':sum(v==s for v in assigned.values()),'images':sum(r['split']==s for r in records),
        'samples':sum(r['split']==s for r in samples),'concept_counts':dict(Counter(r['concept'] for r in samples if r['split']==s))} for s in ['train','validation','test']}
    if any(summary[s]['concept_counts'].get(c,0)<3 for s in summary for c in classes): raise ValueError('类别分布不足，禁止伪造样本')
    atomic_json(root/'splits.json',{'seed':cfg['seed'],'protocol':cfg['protocol'],'algorithm':'rare-first patient group greedy deficits; fixed metadata-only seed42',
        'patient_assignments':assigned,'summary':summary,'records':records,'samples':samples,'audit':check,'manifest_digest':digest(records),'sample_digest':digest(samples)})
    atomic_json(ROOT/'outputs/phase3b/split_audit.json',{'summary':summary,'patient_disjoint':check,'source':'all NIH original official test; custom localization split'})
    print(json.dumps(summary,ensure_ascii=False))


if __name__=='__main__': main()
