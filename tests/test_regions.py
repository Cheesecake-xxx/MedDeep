"""公开格式的合成工程样例；不证明真实授权文件或定位性能。"""
import json
import numpy as np
import pytest
from meddeep.data.regions import (validate_box,patient_split_check,parse_mscxr_coco,
    chex_raw_polygons,chex_rle,box_to_crop,mask_to_crop,chex_patient_records)


def test_box_validation():
    assert validate_box([1,2,3,4],10,10)==[1,2,3,4]
    for b in [[0,0,0,3],[-1,0,2,2],[0,0,11,1],[0,0,float('nan'),1]]:
        with pytest.raises(ValueError): validate_box(b,10,10)
    with pytest.raises(ValueError): validate_box([0,0,1,1],float('nan'),10)


def test_patient_and_image_disjointness():
    a={'patient_id':'p1','image_id':'i1','split':'train'}
    assert patient_split_check([a,a])['patients']==1
    for b in [{**a,'split':'test'},{**a,'patient_id':'p2'},{**a,'patient_id':''}]:
        with pytest.raises(ValueError): patient_split_check([a,b])
    a=chex_patient_records(['patient64541_study1_view1_frontal'],'validation')
    b=chex_patient_records(['patient64541_study2_view1_frontal'],'test')
    with pytest.raises(ValueError): patient_split_check(a+b)
    with pytest.raises(ValueError): chex_patient_records(['unknown.jpg'],'train')


def test_coco_explicit_phrase_and_verified_patient_map(tmp_path):
    data={'images':[{'id':1,'file_name':'x.jpg','width':100,'height':80}],
          'categories':[{'id':2}], 'annotations':[{'id':3,'image_id':1,'category_id':2,
          'bbox':[0,0,10,10],'split':'val','explicit_phrase':'no opacity'}]}
    p=tmp_path/'fixture.json'; p.write_text(json.dumps(data))
    r=parse_mscxr_coco(p,'explicit_phrase',{'1':'verified-patient'})
    assert r[0]['split']=='validation' and r[0]['phrase']=='no opacity'
    with pytest.raises(ValueError): parse_mscxr_coco(p,'guessed_text',{'1':'p'})
    with pytest.raises(ValueError): parse_mscxr_coco(p,'explicit_phrase',{})


def test_chex_polygon_axes_and_rle_roundtrip():
    from pycocotools import mask as cm
    m=chex_raw_polygons({'id':{'img_size':[8,12],'Airspace Opacity':[[[2,1],[5,1],[5,3],[2,3]]]}})['id']['Airspace Opacity']
    assert m.shape==(8,12) and m[2,3]==1 and m[6,3]==0
    rle=cm.encode(np.asfortranarray(m)); rle['counts']=rle['counts'].decode('ascii')
    assert np.array_equal(chex_rle({'id':{'Airspace Opacity':rle}})['id']['Airspace Opacity'],m)
    with pytest.raises(ValueError): chex_rle({'id':{'x':{'size':[2,2],'counts':[5]}}})


def test_box_and_mask_crop_agreement():
    mask=np.zeros((224,448),np.uint8); mask[:,112:336]=1
    b=box_to_crop([112,0,224,224],448,224)
    assert b['xyxy_224']==[0,0,224,224] and b['retained_area_fraction']==1
    assert mask_to_crop(mask).all()
    assert not box_to_crop([0,0,100,100],448,224)['visible']
    for width,height in [(601,512),(512,601)]:
        b=box_to_crop([0,0,width,height],width,height)
        assert b['xyxy_224']==[0,0,224,224]
