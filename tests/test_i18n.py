"""中英展示与真实界面状态回归；语言选项不进入推理。"""
import os
import numpy as np
import pytest
from meddeep.config import ROOT


def test_catalog_and_home_switch_preserve_raw_navigation():
    from streamlit.testing.v1 import AppTest
    app=AppTest.from_file(str(ROOT/'workbench.py'),default_timeout=45).run()
    assert not app.exception
    app.selectbox(key='language').set_value('en').run()
    assert not app.exception and app.radio(key='nav').value=='首页'
    assert 'Multimodal Search' in app.radio(key='nav').options
    assert any(b.label=='Open Multimodal Search' for b in app.button)
    app.selectbox(key='language').set_value('zh').run()
    assert not app.exception and any(b.label=='进入多模态检索' for b in app.button)


@pytest.mark.integration
@pytest.mark.skipif(os.environ.get('MEDDEEP_INTEGRATION')!='1',reason='需要真实模型')
def test_bilingual_seven_pages_preserve_real_queries_results_and_responses():
    from streamlit.testing.v1 import AppTest
    app=AppTest.from_file(str(ROOT/'workbench.py'),default_timeout=180).run()
    app.radio(key='nav').set_value('统一检索').run()
    query='No pleural effusion or pneumothorax.'
    app.text_input(key='search_text').set_value(query)
    next(b for b in app.button if b.label=='开始检索').click().run()
    before=app.session_state['search_result']
    app.slider(key='budget').set_value(7).run()
    app.selectbox(key='language').set_value('en').run()
    assert not app.exception and not app.error
    assert app.radio(key='nav').value=='统一检索'
    assert app.text_input(key='search_text').value==query
    assert app.slider(key='budget').value==7
    assert app.session_state['search_result']==before
    assert app.radio(key='task').value=='文本搜图'
    assert any(b.label=='Search' for b in app.button)
    app.selectbox(key='method').set_value('Local MaxSim（实验性）').run()
    app.radio(key='task').set_value('图像搜图').run()
    assert not app.exception and app.selectbox(key='method').value=='Global Retrieval'
    for page in ['首页','检索对比','模型中心','数据准备','医学概念定位','细粒度交互']:
        app.radio(key='nav').set_value(page).run()
        assert not app.exception and not app.error, page
    app.text_area(key='inspect_text').set_value(query)
    next(b for b in app.button if b.label=='Compute Fine-grained Interaction').click().run()
    assert not app.exception and not app.error
    matrix=app.session_state['inspection']['matrix'].copy()
    assert 'no' in app.session_state['inspection']['query']['tokens']
    app.multiselect[0].set_value([0,1]).run()
    app.slider(key='heat_alpha').set_value(.65).run()
    app.selectbox(key='language').set_value('zh').run()
    assert not app.exception and not app.error
    assert app.text_area(key='inspect_text').value==query
    assert app.multiselect[0].value==[0,1]
    assert app.slider(key='heat_alpha').value==.65
    assert np.array_equal(matrix,app.session_state['inspection']['matrix'])

@pytest.mark.integration
@pytest.mark.skipif(os.environ.get('MEDDEEP_INTEGRATION')!='1',reason='需要真实模型')
def test_english_cuda_search_keeps_device_and_results_on_language_switch():
    import torch
    if not torch.cuda.is_available(): pytest.skip('需要CUDA环境')
    from streamlit.testing.v1 import AppTest
    app=AppTest.from_file(str(ROOT/'workbench.py'),default_timeout=180).run()
    app.selectbox(key='language').set_value('en').run()
    app.selectbox(key='device').set_value('cuda').run()
    app.radio(key='nav').set_value('统一检索').run()
    next(b for b in app.button if b.label=='Search').click().run()
    assert not app.exception and not app.error
    before=app.session_state['search_result']
    app.selectbox(key='language').set_value('zh').run()
    assert not app.exception and not app.error
    assert app.selectbox(key='device').value=='cuda'
    assert app.session_state['search_result']==before
    assert before['context']['device']=='cuda'
