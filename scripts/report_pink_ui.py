"""UI阶段只读验收：保护模型/算法/划分/历史结果及依赖不变。"""
import json
import xml.etree.ElementTree as ET
from meddeep.config import ROOT
from meddeep.storage import atomic_json,file_sha256
from meddeep.ui_theme import theme


def main():
    root=ROOT/'outputs/phase5'; read=lambda p:json.loads(p.read_text(encoding='utf-8'))
    before=read(root/'protected_before.json'); unchanged={name:file_sha256(ROOT/name)==sha for name,sha in before.items()}
    # Phase4发布清单额外核对所有旧CLI脚本和依赖文件；本次未修改。
    release=read(ROOT/'outputs/phase4/release_audit.json')['files']
    for name,entry in release.items():
        if name.startswith('scripts/') and name.endswith('.py') or name.startswith('requirements'):
            unchanged[name]=file_sha256(ROOT/name)==entry['sha256']
    assert all(unchanged.values()),[name for name,same in unchanged.items() if not same]
    tests={}
    for name in ['unit','integration','gpu','theme']:
        cases=ET.parse(root/f'{name}.xml').findall('.//testcase')
        counts={k:sum(c.find(k) is not None for c in cases) for k in ['failure','error','skipped']}
        assert counts['failure']==counts['error']==0
        tests[name]={'passed':len(cases)-sum(counts.values()),**counts}
    browser=read(root/'browser_check.json'); assert not browser['page_errors']
    assert browser['seven_routes']==theme()['navigation']
    report={'phase':'5 UI only','theme':theme()['name'],'tests':tests,'browser':browser,
        'protected_original_files':len(unchanged),'all_protected_hashes_unchanged':True,'protected_files':unchanged,
        'algorithms_modified':False,'training_experiments_added':False,'dependencies_changed':False,
        'route_values_changed':False,'scientific_colormaps_changed':False,
        'ui_files':['configs/ui_theme.json','.streamlit/config.toml','meddeep/ui_theme.py','meddeep/product.py','workbench.py','meddeep/grounding_ui.py'],
        'scope':'CSS, native theme, reusable presentational cards, sidebar visual labels and environment information only; no inference or retrieval path changes'}
    atomic_json(root/'regression_report.json',report)
    print(json.dumps({'tests':tests,'protected_files':len(unchanged),'unchanged':True,'browser_checks':len(browser['checks'])},ensure_ascii=False))


if __name__=='__main__': main()
