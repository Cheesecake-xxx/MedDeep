"""真实NIH影像/模型/页面，显式启用集成；不重新选模或调参。"""
import os,json
import numpy as np
import pytest
import torch
from meddeep.config import ROOT

pytestmark=[pytest.mark.integration,pytest.mark.skipif(os.environ.get('MEDDEEP_INTEGRATION')!='1',reason='真实数据与模型')]


def test_real_region_data_integrity_and_patient_isolation():
    from meddeep.storage import file_sha256
    from meddeep.data.regions import patient_split_check
    split=json.loads((ROOT/'data/phase3b/splits.json').read_text(encoding='utf-8')); records=split['records']
    assert len(records)==880 and sum(len(r['bboxes']) for r in records)==984
    assert patient_split_check(records)['patients']==726
    root=ROOT/'data/phase3b/metadata'
    assert file_sha256(root/'BBox_List_2017.csv')==file_sha256(root/'official_BBox_List_2017.csv')
    for r in records: assert file_sha256(ROOT/'data/phase3b'/r['image_path'])==r['image_sha256']
    evaluation=json.loads((ROOT/'outputs/phase3b/evaluation.json').read_text(encoding='utf-8'))
    assert evaluation['protocol']['sample_digest']==split['sample_digest']
    assert set(evaluation['protocol']['test_ids'])=={r['image_id'] for r in records if r['split']=='test'}


def test_real_region_service_cpu_and_cache():
    from meddeep.grounding_service import GroundingService
    service=GroundingService('cpu'); r=next(x for x in service.records.values() if x['split']=='test'); concept=r['bboxes'][0]['label']
    result=service.inspect(r['image_id'],concept)
    assert result['trained_matrix'].shape[1]==196 and np.isfinite(result['trained_scores']).all()
    assert service.inspect(r['image_id'],concept) is result
    with pytest.raises(ValueError): service.inspect(r['image_id'],'arbitrary free text')
    assert result['boxes']


def test_real_region_workbench_controls_and_old_navigation(monkeypatch):
    import requests
    def deny(*args,**kwargs): raise AssertionError('真实区域推理不应联网')
    monkeypatch.setattr(requests.sessions.Session,'request',deny)
    from streamlit.testing.v1 import AppTest
    app=AppTest.from_file(str(ROOT/'workbench.py'),default_timeout=180).run()
    app.radio(key='nav').set_value('医学概念定位').run()
    assert not app.exception and not app.error
    app.selectbox(key='ground_demo').set_value('成功案例 · 心脏增大').run()
    assert app.selectbox(key='ground_image').value=='00000398_003'
    assert app.selectbox(key='ground_concept').value=='Cardiomegaly'
    app.selectbox(key='ground_demo').set_value('失败案例 · 肺不张').run()
    assert app.selectbox(key='ground_image').value=='00000147_001'
    app.checkbox(key='ground_boxes').set_value(False).run()
    app.slider(key='ground_opacity').set_value(.7).run()
    token=next(r for r in app.radio if r.label=='区域模型 Token')
    token.set_value(token.options[1]).run()
    assert not app.exception and not app.error
    app.radio(key='nav').set_value('统一检索').run()
    next(b for b in app.button if b.label=='开始检索').click().run()
    assert not app.exception and not app.error
    assert app.session_state['search_result']['model']=='Frozen BiomedCLIP'


@pytest.mark.skipif(not torch.cuda.is_available(),reason='CUDA unavailable')
def test_real_region_cpu_cuda_end_to_end():
    from meddeep.grounding_service import GroundingService
    cpu=GroundingService('cpu'); gpu=GroundingService('cuda')
    row=next(r for r in cpu.records.values() if r['split']=='test'); concept=row['bboxes'][0]['label']
    a=cpu.inspect(row['image_id'],concept); b=gpu.inspect(row['image_id'],concept)
    error=float(np.max(np.abs(a['trained_scores']-b['trained_scores'])))
    assert error<.005
    assert np.argmax(a['trained_scores'])==np.argmax(b['trained_scores'])
    from meddeep.storage import atomic_json
    atomic_json(ROOT/'outputs/phase3b/cpu_cuda_check.json',{'image_id':row['image_id'],'concept':concept,
        'maximum_response_error':error,'same_peak_patch':True,'gpu':torch.cuda.get_device_name(0)})
