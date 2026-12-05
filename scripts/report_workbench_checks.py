"""汇总真实验收产物，不创建或修改模型评价结果。"""
import json
import xml.etree.ElementTree as ET
import numpy as np
from meddeep.config import ROOT


def main():
    directory=ROOT/'outputs/phase3a5'
    reports={}
    for name in ['unit','integration','gpu','regions']:
        cases=ET.parse(directory/f'{name}.xml').findall('.//testcase')
        counts={key:sum(c.find(key) is not None for c in cases) for key in ['failure','error','skipped']}
        reports[name]={'total':len(cases),'passed':len(cases)-sum(counts.values()),**counts}
        assert counts['failure']==counts['error']==0
    cpu=json.loads((directory/'cpu_smoke.json').read_text(encoding='utf-8'))
    cuda=json.loads((directory/'cuda_smoke.json').read_text(encoding='utf-8'))
    assert cpu['protected_hashes']==cuda['protected_hashes'] and cpu['protected_unchanged'] and cuda['protected_unchanged']
    same_global=all(a['ids']==b['ids'] for a,b in zip(cpu['cases'][:12],cuda['cases'][:12]))
    delta=max(float(np.max(np.abs(np.array(a['scores'])-np.array(b['scores'])))) for a,b in zip(cpu['cases'][:12],cuda['cases'][:12]))
    browser=json.loads((directory/'browser_check.json').read_text(encoding='utf-8'))
    assert same_global and delta<1e-4 and not browser['page_errors']
    output={'tests':reports,'real_smoke_cases_per_device':14,'demo_pairs':32,
        'gpu':cuda['gpu'],'protected_hashes_unchanged':True,'cpu_cuda_global_top3_ids_equal':same_global,
        'cpu_cuda_global_max_score_difference':delta,'browser':browser,
        'new_training':False,'phase3a_test_reopened':False,'real_region_dataset_validated':False}
    (directory/'report.json').write_text(json.dumps(output,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(output['tests']))


if __name__=='__main__': main()
