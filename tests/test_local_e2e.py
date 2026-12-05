"""真实模型的独立工作台与两阶段原型；环境变量显式开启。"""
import os
import json
import numpy as np
import pytest
from meddeep.config import ROOT,load_config

pytestmark=[pytest.mark.integration,pytest.mark.skipif(os.environ.get('MEDDEEP_INTEGRATION')!='1',reason='需要真实数据与权重')]


def test_real_two_stage_and_original_scores_unchanged():
    from meddeep.retrieval.local_service import TwoStageRetrieval
    service=TwoStageRetrieval(load_config())
    frozen=json.loads((ROOT/'outputs/smoke_results.json').read_text(encoding='utf-8'))['cases'][0]
    query='Head CT demonstrating left parotiditis.'
    before=service.global_service.search('text_to_image',text=query,k=5)
    assert [r['id'] for r in before['results']]==[r['id'] for r in frozen['results']]
    assert np.allclose([r['score'] for r in before['results']],[r['score'] for r in frozen['results']],atol=1e-6)
    first=service.global_service.records[0]['id']
    for mode in ['text_to_image','image_to_text']:
        result=service.search(mode,query,first,candidates=10,alpha=1,k=5)
        assert [r['id'] for r in result['global']]==[r['id'] for r in result['reranked']]
        assert all(np.isfinite(r['local_score']) for r in result['reranked'])


def test_real_local_workbench_token_switch_and_overlay(monkeypatch):
    import requests
    def deny(*args,**kwargs): raise AssertionError('不应联网')
    monkeypatch.setattr(requests.sessions.Session,'request',deny)
    from streamlit.testing.v1 import AppTest
    app=AppTest.from_file(str(ROOT/'local_app.py'),default_timeout=180).run()
    assert not app.exception
    app.button[0].click().run()
    assert not app.exception and not app.error
    result=app.session_state['local_result']
    assert result['matrix'].shape[1]==196
    app.selectbox[1].set_value(app.selectbox[1].options[1]).run()
    assert not app.exception
