"""真实本地图文的统一工作台验收；不读取正式 Test 或调参。"""
import os
import numpy as np
import pytest
import torch
from meddeep.config import ROOT

pytestmark=[pytest.mark.integration,pytest.mark.skipif(os.environ.get('MEDDEEP_INTEGRATION')!='1',reason='真实模型需显式启用')]


def test_workspace_original_order_cache_and_directions():
    from meddeep.workspace import Workspace
    ws=Workspace('cpu'); text='No pleural effusion or pneumothorax.'; image=ws.base.records[0]['id']
    ws.search('infonce','text_to_image',text,image,5)
    assert ws.base.encoder is ws.model('infonce').encoder
    before=ws.base.search('text_to_image',text,image,5)['results']
    for mode in ['text_to_image','image_to_text']:
        r=ws.compare(mode,text,image,5,10,1)
        assert [x['id'] for x in r['Global Retrieval']]==[x['id'] for x in r['Global + Local']]
        assert len(r['Local MaxSim'])==5
    after=ws.base.search('text_to_image',text,image,5)['results']
    assert [x['id'] for x in before]==[x['id'] for x in after]
    assert np.array_equal([x['score'] for x in before],[x['score'] for x in after])
    snapshot={p:p.stat().st_mtime_ns for p in ws.local.root.rglob('*.npz')}
    ws.compare('text_to_image',text,image,3,12,.75)
    assert snapshot=={p:p.stat().st_mtime_ns for p in ws.local.root.rglob('*.npz')}
    assert ws.query(text) is ws.query(text)


def test_workbench_navigation_models_and_all_search_modes(monkeypatch):
    import requests
    def deny(*a,**kw): raise AssertionError('界面推理不应联网')
    monkeypatch.setattr(requests.sessions.Session,'request',deny)
    from streamlit.testing.v1 import AppTest
    app=AppTest.from_file(str(ROOT/'workbench.py'),default_timeout=180).run()
    assert not app.exception
    app.radio(key='nav').set_value('统一检索').run()
    for task in ['文本搜图','图像搜文','图像搜图','图文联合检索']:
        app.radio(key='task').set_value(task).run()
        for model in ['Frozen BiomedCLIP','Phase 2 InfoNCE','Phase 2 Hard Negative']:
            app.selectbox(key='global_model').set_value(model)
            next(b for b in app.button if b.label=='开始检索').click().run()
            assert not app.exception and not app.error
            assert len(app.session_state['search_result']['global']['results'])==5
    for task in ['文本搜图','图像搜文']:
        app.radio(key='task').set_value(task).run()
        for method in ['Local MaxSim（实验性）','Global + Local（实验性）']:
            app.selectbox(key='method').set_value(method)
            next(b for b in app.button if b.label=='开始检索').click().run()
            assert not app.exception and not app.error
    for page in ['检索对比','模型中心','数据准备','统一检索']:
        app.radio(key='nav').set_value(page).run()
        assert not app.exception
    app.radio(key='nav').set_value('检索对比').run()
    next(b for b in app.button if b.label=='开始检索').click().run()
    assert not app.exception and not app.error
    assert len(app.session_state['search_result']['comparison'])==3


def test_workbench_token_fragment_and_state():
    from streamlit.testing.v1 import AppTest
    app=AppTest.from_file(str(ROOT/'workbench.py'),default_timeout=180).run()
    app.radio(key='nav').set_value('细粒度交互').run()
    app.text_area(key='inspect_text').set_value('No pleural effusion or pneumothorax.')
    next(b for b in app.button if b.label=='计算细粒度交互').click().run()
    assert not app.exception and not app.error
    r=app.session_state['inspection']; assert 'no' in r['query']['tokens'] and r['matrix'].shape[1]==196
    app.multiselect[0].set_value([0,1]).run()
    assert not app.exception
    app.radio(key='nav').set_value('模型中心').run()
    app.radio(key='nav').set_value('细粒度交互').run()
    assert app.text_area(key='inspect_text').value=='No pleural effusion or pneumothorax.'
    assert app.session_state['inspection']['input_text']=='No pleural effusion or pneumothorax.'


def test_home_routes_to_three_real_demos():
    from streamlit.testing.v1 import AppTest
    app=AppTest.from_file(str(ROOT/'workbench.py'),default_timeout=180).run()
    assert app.radio(key='nav').value=='首页' and not app.exception
    next(b for b in app.button if b.label=='开始检索演示').click().run()
    assert app.radio(key='nav').value=='统一检索'
    app.radio(key='nav').set_value('首页').run()
    next(b for b in app.button if b.label=='开始交互演示').click().run()
    assert app.radio(key='nav').value=='细粒度交互'
    app.radio(key='nav').set_value('首页').run()
    next(b for b in app.button if b.label=='开始定位演示').click().run()
    assert app.radio(key='nav').value=='医学概念定位' and not app.exception


@pytest.mark.skipif(not torch.cuda.is_available(),reason='需要 CUDA 环境')
def test_workbench_cuda_device_switch():
    from streamlit.testing.v1 import AppTest
    app=AppTest.from_file(str(ROOT/'workbench.py'),default_timeout=180).run()
    app.selectbox(key='device').set_value('cuda').run()
    app.radio(key='nav').set_value('统一检索').run()
    next(b for b in app.button if b.label=='开始检索').click().run()
    assert not app.exception and not app.error
    assert app.session_state['search_result']['context']['device']=='cuda'
    app.radio(key='nav').set_value('细粒度交互').run()
    next(b for b in app.button if b.label=='计算细粒度交互').click().run()
    assert not app.exception and not app.error
    assert app.session_state['inspection']['device']=='cuda'
