import pytest
from meddeep.translation import has_chinese,fixed_concept,validate,CONCEPTS

def test_fixed_concepts_and_mixed_languages():
    assert len(CONCEPTS)==8
    assert fixed_concept('肺结节')=='Pulmonary nodule'
    assert fixed_concept('没有肺结节') is None
    assert has_chinese('CT左肺结节') and not has_chinese('CT left lung nodule')

def test_negation_laterality_and_severity_are_flagged():
    assert not validate('左侧无肺结节','No left pulmonary nodule')
    assert len(validate('左侧无肺结节','right pulmonary nodule'))>=2
    assert validate('右侧重度胸腔积液','left mild pleural effusion')
    assert validate('未见肺炎','Pneumonia')
    assert not validate('未见肺炎','Negative for pneumonia')
