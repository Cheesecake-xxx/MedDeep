"""Phase3B独立局部头及真实框监督，不改变全局检索模型。

所有框仅表示医生框选区域，框内不等于逐像素病变；空间CE是在一对
已标注图像/概念内部归一化，不把其他疾病或未标注图像当作确定负例。
"""
from pathlib import Path
import json
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
from meddeep.config import ROOT
from meddeep.data.regions import box_to_crop
from meddeep.visualization.responses import resize_crop_geometry


def settings() -> dict:
    return json.loads((ROOT/'configs/phase3b.json').read_text(encoding='utf-8'))


def union_area(rectangles:list[list[float]]) -> float:
    """连续坐标矩形并集面积：x扫描线+y区间合并，重叠框不重复计数。"""
    if not rectangles: return 0.
    xs=sorted({r[i] for r in rectangles for i in (0,2)})
    area=0.
    for left,right in zip(xs,xs[1:]):
        intervals=sorted((r[1],r[3]) for r in rectangles if r[0]<right and r[2]>left)
        length=0.; end=-float('inf')
        for low,high in intervals:
            length+=max(0.,high-max(low,end)); end=max(end,high)
        area+=(right-left)*length
    return area


def patch_coverage(boxes:list[list[float]],width:int,height:int) -> np.ndarray:
    """每个16×16 patch被同类别框并集覆盖的比例，范围[0,1]。"""
    transformed=[box_to_crop(b,width,height)['xyxy_224'] for b in boxes]
    coverage=[]
    for row in range(14):
        for col in range(14):
            clipped=[]
            for x0,y0,x1,y1 in transformed:
                r=[max(col*16,x0),max(row*16,y0),min((col+1)*16,x1),min((row+1)*16,y1)]
                if r[2]>r[0] and r[3]>r[1]: clipped.append(r)
            coverage.append(union_area(clipped)/256.)
    return np.asarray(coverage,dtype=np.float32)


def spatial_targets(coverage:torch.Tensor) -> torch.Tensor:
    if coverage.ndim!=2 or not torch.isfinite(coverage).all() or (coverage<0).any() or (coverage>1+1e-6).any():
        raise ValueError('区域覆盖必须是[B,196]有限比例')
    if coverage.shape[1]!=196 or (coverage.sum(-1)<=0).any(): raise ValueError('目标区域不可见或Patch维度错误')
    return coverage/coverage.sum(-1,keepdim=True)


def spatial_loss(logits:torch.Tensor,coverage:torch.Tensor) -> torch.Tensor:
    if logits.shape!=coverage.shape: raise ValueError('空间logits/目标错位')
    return -(spatial_targets(coverage)*F.log_softmax(logits,dim=-1)).sum(-1).mean()


class LocalAlignment(nn.Module):
    """独立768→256→128双头，和Phase2残差头无关。

    LayerNorm处理冻结隐藏状态的尺度；归一化之后逐Token/Patch点积。
    有效Token取均值产生文本条件空间logits，除以固定温度后在196格softmax。
    反向传播只流入这两个小MLP，缓存特征与冻结编码器无梯度。
    """
    def __init__(self,config:dict):
        super().__init__(); self.config=config
        def head(): return nn.Sequential(nn.LayerNorm(config['input_dim']),nn.Linear(config['input_dim'],config['hidden_dim']),
            nn.GELU(),nn.Dropout(config['dropout']),nn.Linear(config['hidden_dim'],config['output_dim']))
        self.text_head=head(); self.patch_head=head()

    def forward(self,text:torch.Tensor,patch:torch.Tensor,mask:torch.Tensor) -> dict:
        if text.ndim!=3 or patch.ndim!=3 or mask.shape!=text.shape[:2] or (~mask.any(-1)).any(): raise ValueError('无效Token/维度')
        q=F.normalize(self.text_head(text),dim=-1); v=F.normalize(self.patch_head(patch),dim=-1)
        matrix=torch.einsum('bld,bnd->bln',q,v)
        scores=(matrix*mask[:,:,None]).sum(1)/mask.sum(1,keepdim=True)
        logits=scores/self.config['temperature']
        return {'matrix':matrix,'scores':scores,'logits':logits,'probability':logits.softmax(-1)}


def pointing_hit(scores:np.ndarray,boxes:list[list[float]],width:int,height:int) -> bool:
    """最大响应Patch中心逆映射原图后是否在任一同类别真值框内。"""
    row,col=divmod(int(np.argmax(scores)),14); g=resize_crop_geometry(width,height)
    # 框为连续边缘坐标；patch中心是预处理边缘坐标8+16*k。
    x=(col*16+8+g['crop_left'])*width/g['resized_size'][0]
    y=(row*16+8+g['crop_top'])*height/g['resized_size'][1]
    return any(b[0]<=x<=b[0]+b[2] and b[1]<=y<=b[1]+b[3] for b in boxes)


def localization_metrics(scores:np.ndarray,coverage:np.ndarray,boxes:list[list[float]],width:int,height:int,temperature:float=.07) -> dict:
    p=torch.tensor(scores/temperature,dtype=torch.float32).softmax(-1).numpy()
    top=np.argsort(-scores,kind='stable')[:40] # 固定ceil(196*20%)，不在Test调阈值。
    return {'pointing':float(pointing_hit(scores,boxes,width,height)),
        'mass_in_box_union':float(p@coverage),'box_area_fraction':float(coverage.mean()),
        'top20_region_coverage':float(coverage[top].sum()/coverage.sum())}
