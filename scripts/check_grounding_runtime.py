"""分别在CPU/GPU项目环境执行真实推理并核对历史权重和缓存。"""
import argparse,json
import numpy as np
from meddeep.config import ROOT,configure_runtime
from meddeep.grounding_service import GroundingService
from meddeep.storage import atomic_json,atomic_npz,file_sha256


def main():
    configure_runtime(); parser=argparse.ArgumentParser(); parser.add_argument('--device',default='cpu'); args=parser.parse_args()
    previous=json.loads((ROOT/'outputs/phase3a5/cpu_smoke.json').read_text(encoding='utf-8'))['protected_hashes']
    current={name:file_sha256(ROOT/name) for name in previous}
    if current!=previous: raise ValueError('历史缓存或checkpoint变化')
    service=GroundingService(args.device); row=next(r for r in service.records.values() if r['split']=='test'); concept=row['bboxes'][0]['label']
    result=service.inspect(row['image_id'],concept)
    atomic_npz(ROOT/'outputs/phase3b'/f'runtime_{args.device}.npz',scores=result['trained_scores'],matrix=result['trained_matrix'])
    record={'device':args.device,'image_id':row['image_id'],'concept':concept,'cache_signature':service.store.signature,
        'protected_hashes_unchanged':True,'protected_hashes':current,'model_sha':service.sha,'metrics':result['metrics']}
    other=ROOT/'outputs/phase3b'/f'runtime_{"cuda" if args.device=="cpu" else "cpu"}.npz'
    if other.exists():
        with np.load(other) as data:
            record['cross_environment_max_score_difference']=float(np.max(np.abs(result['trained_scores']-data['scores'])))
            record['cross_environment_same_peak']=int(result['trained_scores'].argmax())==int(data['scores'].argmax())
        assert record['cross_environment_max_score_difference']<.005 and record['cross_environment_same_peak']
    atomic_json(ROOT/'outputs/phase3b'/f'runtime_{args.device}.json',record); print(json.dumps(record,ensure_ascii=False))


if __name__=='__main__': main()
