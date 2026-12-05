import json
from meddeep.config import ROOT
from meddeep.storage import atomic_json

if __name__=='__main__':
    out=ROOT/'outputs/phase3a'; r=json.loads((out/'validation_results.json').read_text())
    baseline=json.loads((ROOT/'outputs/phase2/baseline_validation.json').read_text())
    unchanged={d:r['methods'][d]['global']['ranks']==baseline['details'][d]['ranks'] for d in r['methods']}
    assert all(unchanged.values())
    lines=['| Direction | Method | R@1 | R@5 | R@10 | MRR |','|---|---|---:|---:|---:|---:|']
    for direction,entries in r['methods'].items():
        for name,v in entries.items():
            m=v['metrics']
            lines.append('| {} | {} | {:.4f} | {:.4f} | {:.4f} | {:.6f} |'.format(direction,name,m['recall@1'],m['recall@5'],m['recall@10'],m['mrr']))
    (out/'comparison.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    atomic_json(out/'decision.json',{'global_validation_ranks_unchanged':unchanged,'passed_value_gate':r['passed_value_gate'],
        'test_evaluated_in_phase3a':False,'local_training_started':False,'further_complexity_stopped':not r['passed_value_gate'],
        'note':'regional response diagnostic only; no grounding accuracy claim'})
    print('Global ranks unchanged:',unchanged,'Gate:',r['passed_value_gate'])
