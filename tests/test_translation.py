import pytest
from meddeep.translation import has_chinese,fixed_concept,validate,CONCEPTS

def test_fixed_concepts_and_mixed_languages():
    assert len(CONCEPTS)==14
    assert fixed_concept('肺结节')=='Pulmonary nodule'
    assert fixed_concept('没有肺结节') is None
    assert has_chinese('CT左肺结节') and not has_chinese('CT left lung nodule')

def test_negation_laterality_and_severity_are_flagged():
    assert not validate('左侧无肺结节','No left pulmonary nodule')
    assert len(validate('左侧无肺结节','right pulmonary nodule'))>=2
    assert validate('右侧重度胸腔积液','left mild pleural effusion')
    assert validate('未见肺炎','Pneumonia')
    assert not validate('未见肺炎','Negative for pneumonia')

def test_protection_preserves_separate_original_and_machine_output(monkeypatch):
    import meddeep.translation as t
    monkeypatch.setattr(t,'translate',lambda text:'No' if '无' in text else text)
    result=t.translate_protected('无气胸',raw='no anger of chest')
    assert result['raw']=='no anger of chest'
    assert 'Pneumothorax' in result['protected']
    assert result['concepts']==['Pneumothorax']


def test_uncertainty_bilateral_and_moderate_warnings():
    assert any('不能排除' in x for x in validate('不能排除气胸','No pneumothorax'))
    assert not any('不能排除' in x for x in validate('不能排除气胸','Pneumothorax cannot be excluded'))
    assert any('双侧' in x for x in validate('双肺肺炎','Left lung pneumonia'))
    assert any('中度' in x for x in validate('中度肺炎','Mild pneumonia'))
    assert any('不确定性' in x for x in validate('疑似肺炎','Pneumonia'))
