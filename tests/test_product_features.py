"""产品检索库、影像类型和ROI的实际边界测试。"""
import os
import pytest
from meddeep.workspace import infer_modality
from meddeep.translation import REGISTRY,fixed_concept,validate


def test_modality_is_conservative_and_labeled_inference():
    assert infer_modality('Axial CT of abdomen')=='ct'
    assert infer_modality('Chest X-ray shows opacity')=='xray'
    assert infer_modality('CT and MRI comparison')=='unknown'
    assert infer_modality('A medical image')=='unknown'


def test_14_concepts_and_negation():
    assert len(REGISTRY)==14
    assert sum('region_supervised' in x['functions'] for x in REGISTRY.values())==8
    assert fixed_concept('肺水肿')=='Pulmonary edema'
    assert fixed_concept('未见气胸') is None
    assert validate('未见气胸','Pneumothorax')


@pytest.mark.integration
@pytest.mark.skipif(os.environ.get('MEDDEEP_INTEGRATION')!='1',reason='需要真实缓存和模型')
def test_libraries_and_full_image_roi_match():
    from PIL import Image
    from meddeep.workspace import Workspace
    from meddeep.roi_search import roi_retrieval
    for library,count in [('demo',32),('standard',1000),('extended',5000)]:
        w=Workspace('cpu',library);assert len(w.base.records)==count
        row=w.base.records[0];q='Chest X-ray.'
        for mode in ['text_to_image','image_to_text','image_to_image','image_text_to_image']:
            assert len(w.search('frozen',mode,q,row['id'],3)['results'])==3
    w=Workspace('cpu','demo');row=w.base.records[0]
    with Image.open(w.cfg['paths']['data']/row['image_path']) as image:box=(0,0,*image.size)
    result=roi_retrieval(w,row['id'],box,5)
    assert [x['id'] for x in result['roi_images']]==[x['id'] for x in result['full_images']]
    assert [x['id'] for x in result['roi_texts']]==[x['id'] for x in result['full_texts']]
    with pytest.raises(ValueError): roi_retrieval(w,row['id'],(2,2,2,3),5)
