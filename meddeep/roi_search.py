"""局部裁剪后用原始BiomedCLIP重新编码，查询现有全局索引。"""
import time
from PIL import Image
from meddeep.models.biomedclip import BiomedCLIPEncoder


def roi_retrieval(workspace,image_id,box,k=5):
    base=workspace.base
    if image_id not in base.id_to_position:raise ValueError('请先选择当前检索库中的图像')
    row=base.records[base.id_to_position[image_id]]
    with Image.open(workspace.cfg['paths']['data']/row['image_path']) as source:
        image=source.convert('RGB');x0,y0,x1,y1=map(int,box)
        if not (0<=x0<x1<=image.width and 0<=y0<y1<=image.height):raise ValueError('ROI坐标应在图像内且宽高为正')
        crop=image.crop((x0,y0,x1,y1))
    start=time.perf_counter()
    if base.encoder is None:base.encoder=BiomedCLIPEncoder(workspace.cfg)
    if base.encoder.signature!=base.signature:raise ValueError('ROI编码器与索引签名不匹配')
    vector=base.encoder.encode_images([crop])[0]
    def find(index,exclude):
        return [{'rank':rank+1,'score':score,**base.records[position]} for rank,(position,score) in enumerate(index.search(vector,k,exclude_id=exclude))]
    roi_images=find(base.images,image_id);roi_texts=find(base.texts,None)
    full_images=base.search('image_to_image',image_id=image_id,k=k)['results']
    full_texts=base.search('image_to_text',image_id=image_id,k=k)['results']
    return {'box':[x0,y0,x1,y1],'image_id':image_id,'roi_images':roi_images,'roi_texts':roi_texts,'full_images':full_images,'full_texts':full_texts,'seconds':time.perf_counter()-start}
