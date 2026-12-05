"""发布允许清单与凭据防漏；不访问或输出真实凭据。"""
from pathlib import Path
from scripts.package_release import allowed,scan_text,audit_links


def test_public_allowlist_excludes_runtime_assets():
    for name in ['data/x.png','checkpoints/a.pt','indexes/x.npz','.venv/Scripts/python.exe','.streamlit/secrets.toml','.env','outputs/report.json','docs/assets/unknown.png']:
        assert not allowed(Path(name))
    assert allowed(Path('meddeep/data/regions.py'))
    assert allowed(Path('docs/assets/final_grounding_failure.png'))
    assert allowed(Path('.streamlit/config.toml'))
    assert allowed(Path('outputs/.gitkeep'))


def test_secret_scanner_detects_fixtures_without_echoing_values():
    assert scan_text('credential='+'hf_'+'a'*30)==['hf_credential']
    assert 'signed_or_credential_url' in scan_text('https://example.invalid/a?'+'Sign'+'ature='+'synthetic')
    assert not scan_text('https://huggingface.co/datasets/timm/nih-chest-xray-14')


def test_internal_link_audit(tmp_path):
    p=tmp_path/'README.md'; p.write_text('[bad](missing.md)\n[external](https://example.invalid)')
    assert len(audit_links(tmp_path))==1


def test_homepage_and_missing_resources_do_not_fake_results(monkeypatch):
    from meddeep.config import ROOT
    from meddeep.workspace import Workspace
    from streamlit.testing.v1 import AppTest
    def unavailable(*args,**kwargs): raise FileNotFoundError('Test-only missing local resource')
    # 完整套件可能已缓存真实Workspace；缺资源测试必须隔离资源缓存。
    import streamlit as st
    st.cache_resource.clear()
    monkeypatch.setattr(Workspace,'__init__',unavailable)
    app=AppTest.from_file(str(ROOT/'workbench.py'),default_timeout=30).run()
    assert not app.exception and app.radio(key='nav').value=='首页'
    app.radio(key='nav').set_value('统一检索').run()
    assert not app.exception and app.warning
    assert '本地资源尚未准备完整' in app.warning[0].value
