"""区域标注接口准备；没有授权文件时不产生任何训练或评价结果。

MS-CXR 使用官方声明的 COCO JSON；自由文本字段由真实文件显式指定，
不猜测未公开字段。CheXlocalize 使用官方脚本的 polygon/img_size 和 COCO RLE。
"""
import json
import re
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from meddeep.visualization.responses import resize_crop_geometry


def validate_box(box,width,height):
    b=np.asarray(box,dtype=float)
    if b.shape!=(4,) or not np.isfinite(b).all(): raise ValueError('bbox 必须是有限 COCO xywh')
    x,y,w,h=b
    if not np.isfinite([width,height]).all() or width<=0 or height<=0 or x<0 or y<0 or w<=0 or h<=0 or x+w>width+1e-5 or y+h>height+1e-5:
        raise ValueError('bbox 超出图像或面积非正')
    return b.tolist()


def patient_split_check(records):
    mapping={}; images={}
    for row in records:
        patient=row['patient_id']; split=row['split']; image=row['image_id']
        if not patient or split not in {'train','validation','test'}: raise ValueError('缺少患者标识或非法 split')
        if patient in mapping and mapping[patient]!=split: raise ValueError('患者跨划分泄漏')
        if image in images and images[image]!=(patient,split): raise ValueError('图像ID的患者/划分映射冲突')
        mapping[patient]=split; images[image]=(patient,split)
    return {'patients':len(mapping),'images':len(images),'passed':True}


def chex_patient_records(image_ids:list[str],split:str) -> list[dict]:
    """核对官方扁平化 CheXpert ID；未知命名拒绝猜测，患者号仅在同一数据源内有效。"""
    rows=[]
    for image_id in image_ids:
        match=re.fullmatch(r'(patient[0-9]+)_study[0-9]+_view[0-9]+_(frontal|lateral)',image_id)
        if match is None: raise ValueError('未知CheXlocalize图像ID，需真实映射表核验')
        rows.append({'image_id':image_id,'patient_id':match.group(1),'split':split})
    patient_split_check(rows)
    return rows


def parse_mscxr_coco(path:Path,phrase_field:str,patient_ids:dict):
    data=json.loads(Path(path).read_text(encoding='utf-8'))
    images={}; categories={c['id'] for c in data['categories']}
    for image in data['images']:
        if image['id'] in images: raise ValueError('重复image id')
        images[image['id']]=image
    rows=[]; seen=set()
    for annotation in data['annotations']:
        if annotation['id'] in seen: raise ValueError('重复annotation id')
        seen.add(annotation['id'])
        image=images[annotation['image_id']]
        if annotation['category_id'] not in categories: raise ValueError('未知类别')
        phrase=annotation.get(phrase_field)
        if not isinstance(phrase,str) or not phrase.strip(): raise ValueError('指定文本字段缺失或为空，需核对真实schema')
        patient=patient_ids.get(str(image['id'])) or patient_ids.get(Path(image['file_name']).stem)
        if patient is None: raise ValueError('缺少外部核验过的图像→患者映射，不推测患者身份')
        split={'val':'validation','validation':'validation','train':'train','test':'test'}.get(annotation['split'])
        rows.append({'image_id':image['id'],'file_name':image['file_name'],'patient_id':str(patient),'split':split,
            'phrase':phrase,'bbox':validate_box(annotation['bbox'],image['width'],image['height']),
            'width':image['width'],'height':image['height'],'annotation_id':annotation['id']})
    patient_split_check(rows)
    return rows


def chex_raw_polygons(data:dict):
    """官方 gt_annotations JSON：image_id -> img_size:[H,W], pathology:多边形列表。"""
    result={}
    for image_id,entry in data.items():
        height,width=entry['img_size']
        if int(height)!=height or int(width)!=width or min(height,width)<=0: raise ValueError('非法img_size')
        result[image_id]={}
        for disease,polygons in entry.items():
            if disease=='img_size': continue
            mask=Image.new('1',(width,height)); draw=ImageDraw.Draw(mask)
            for polygon in polygons:
                points=np.asarray(polygon,dtype=float)
                if points.ndim!=2 or points.shape[1]!=2 or len(points)<3 or not np.isfinite(points).all(): raise ValueError('无效多边形')
                if (points<0).any() or (points[:,0]>width).any() or (points[:,1]>height).any(): raise ValueError('多边形越界')
                draw.polygon([tuple(p) for p in points],fill=1)
            result[image_id][disease]=np.asarray(mask,dtype=np.uint8)
    return result


def chex_rle(data:dict):
    """官方 gt_segmentations JSON：image_id -> pathology -> {size:[H,W], counts:COCO RLE}。"""
    from pycocotools import mask as coco_mask
    result={}
    for image_id,tasks in data.items():
        result[image_id]={}
        for task,rle in tasks.items():
            height,width=rle['size']; counts=rle['counts']
            if min(height,width)<=0: raise ValueError('RLE尺寸非法')
            if isinstance(counts,list):
                if any(not isinstance(x,int) or x<0 for x in counts) or sum(counts)!=height*width: raise ValueError('RLE计数非法')
                rle=coco_mask.frPyObjects(rle,height,width)
            else: rle={**rle,'counts':counts.encode('ascii') if isinstance(counts,str) else counts}
            decoded=coco_mask.decode(rle)
            if decoded.shape!=(height,width) or not np.isin(decoded,[0,1]).all(): raise ValueError('RLE解码异常')
            result[image_id][task]=decoded
    return result


def box_to_crop(box,width,height):
    x,y,w,h=validate_box(box,width,height); g=resize_crop_geometry(width,height); nw,nh=g['resized_size']
    a=np.array([x*nw/width-g['crop_left'],y*nh/height-g['crop_top'],(x+w)*nw/width-g['crop_left'],(y+h)*nh/height-g['crop_top']])
    clipped=np.clip(a,0,224); original_area=(a[2]-a[0])*(a[3]-a[1])
    visible=max(0,clipped[2]-clipped[0])*max(0,clipped[3]-clipped[1])/original_area
    return {'xyxy_224':clipped.tolist(),'retained_area_fraction':float(visible),'visible':visible>0}


def mask_to_crop(mask):
    if mask.ndim!=2 or not np.isin(mask,[0,1]).all(): raise ValueError('需要二维二值原图mask')
    height,width=mask.shape; g=resize_crop_geometry(width,height)
    image=Image.fromarray(mask.astype(np.uint8)).resize(tuple(g['resized_size']),Image.Resampling.NEAREST)
    left,top=g['crop_left'],g['crop_top']
    return np.asarray(image.crop((left,top,left+224,top+224)))
