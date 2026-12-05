"""上下文帮助的真实覆盖与界面隔离回归。"""
import os
import re
import pytest
from meddeep.config import ROOT
from meddeep.ui_help import help_catalog,help_text,help_markup,CONTROL_TOPICS


def test_help_is_bilingual_specific_and_safely_rendered():
    entries=help_catalog()
    assert len(entries)>=60
    for topic,entry in entries.items():
        assert len(entry['zh'])>25 and len(entry['en'])>40
        assert not re.search('[\u4e00-\u9fff]',entry['en'])
        markup=help_markup(topic,'zh')
        assert '<summary aria-label=' in markup and 'role="note"' in markup
        assert f'data-help-topic="{topic}"' in markup
    assert set(CONTROL_TOPICS.values())<=entries.keys()
    assert '不是' in help_text('response_image','zh') or '不证明' in help_text('response_image','zh')
    assert 'diagnostic confidence' in help_text('result','en') and 'None' in help_text('result','en')
    assert 'Recall@K' in help_text('retrieval_metrics','en')


@pytest.mark.integration
@pytest.mark.skipif(os.environ.get('MEDDEEP_INTEGRATION')!='1',reason='需要真实本地数据与模型')
def test_seven_pages_controls_have_help_and_results_survive_language_switch():
    from streamlit.testing.v1 import AppTest
    app=AppTest.from_file(str(ROOT/'workbench.py'),default_timeout=180).run()
    for page in ['首页','统一检索','细粒度交互','检索对比','医学概念定位','模型中心','数据准备']:
        app.radio(key='nav').set_value(page).run()
        assert not app.exception and not app.error,page
        for kind in ['selectbox','radio','text_input','text_area','slider','checkbox']:
            for widget in getattr(app,kind):
                if widget.key not in {'language','nav'}: assert widget.proto.help, (page,kind,widget.key)
        assert any('md-context-help' in item.value for item in app.markdown)
    app.radio(key='nav').set_value('统一检索').run()
    next(b for b in app.button if b.label=='开始检索').click().run()
    assert not app.exception and not app.error
    before=app.session_state['search_result']
    app.selectbox(key='language').set_value('en').run()
    assert not app.exception and not app.error
    assert app.session_state['search_result']==before
    assert 'maximum number' in app.slider(key='budget').proto.help
    assert 'NVIDIA' in app.selectbox(key='device').proto.help
