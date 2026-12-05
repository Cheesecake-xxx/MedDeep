"""Phase4只读核对：历史权重/报告、缓存、环境资源及最终验收摘要。"""
import json,subprocess,sys
import xml.etree.ElementTree as ET
from pathlib import Path
import torch,psutil
from meddeep.config import ROOT
from meddeep.storage import atomic_json,file_sha256
from scripts.preflight import check


def main():
    root=ROOT/'outputs/phase4'; public=ROOT/'docs/evidence'; public.mkdir(exist_ok=True)
    read=lambda path:json.loads((ROOT/path).read_text(encoding='utf-8'))
    preserved={}
    for name,record in read('docs/evidence/weights_manifest.json')['files'].items():
        preserved[name]=file_sha256(ROOT/name)==record['sha256']
    for name,expected in read('docs/evidence/source_hashes.json').items(): preserved[name]=file_sha256(ROOT/name)==expected
    baseline=read('outputs/phase3a5/cpu_smoke.json')['protected_hashes']
    preserved.update({name:file_sha256(ROOT/name)==expected for name,expected in baseline.items()})
    assert all(preserved.values()),'历史资产哈希变化'
    tests={}
    for name in ['unit','integration','gpu']:
        cases=ET.parse(root/f'{name}.xml').findall('.//testcase'); counts={k:sum(c.find(k) is not None for c in cases) for k in ['failure','error','skipped']}
        tests[name]={'passed':len(cases)-sum(counts.values()),**counts}
        assert counts['failure']==counts['error']==0
    browser=read('outputs/phase4/browser_check.json'); assert not browser['page_errors']
    pip=subprocess.run([sys.executable,'-m','pip','check'],capture_output=True,text=True)
    assert pip.returncode==0
    runtime={'environment':check('cuda' if torch.cuda.is_available() else 'cpu'),'pip_check':pip.stdout.strip(),
        'free_ram_gib_at_check':round(psutil.virtual_memory().available/2**30,2)}
    # 公开摘要不包含机器账号路径/原始患者列表/完整运行日志。
    summary={'project':'MedDeep: Medical Multimodal Intelligence System with Fine-grained Vision-Language Alignment',
        'phase':'4 final delivery','new_training':False,'new_model':False,'historical_assets_hash_unchanged':True,
        'preserved_asset_count':len(preserved),'tests':tests,'browser_check_count':len(browser['checks']),'browser_errors':browser['page_errors'],
        'default_backend':'NumPy exact','faiss_deployment_verified':False,'default_model':'Frozen BiomedCLIP',
        'core_development_status':'complete; maintenance only','external_github_push':False}
    if (root/'public-unit.xml').exists():
        cases=ET.parse(root/'public-unit.xml').findall('.//testcase')
        counts={k:sum(c.find(k) is not None for c in cases) for k in ['failure','error','skipped']}
        assert counts['failure']==counts['error']==0
        summary['exported_source_unit_tests']={'passed':len(cases)-sum(counts.values()),**counts,
            'scope':'exported source tree with no original dataset, model weights or audit tensors'}
    atomic_json(root/'final_checks.json',{**summary,'preserved_assets':preserved,'runtime':runtime})
    atomic_json(public/'final_checks.json',summary)
    print(json.dumps(summary,ensure_ascii=False,indent=2))


if __name__=='__main__': main()
