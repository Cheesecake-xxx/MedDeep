"""14x14 响应的几何映射；裁剪丢失区域保持 NaN，不伪造响应。"""
import numpy as np
import torch
from torch.nn import functional as F


def resize_crop_geometry(width: int,height: int) -> dict:
    if min(width,height)<1: raise ValueError('图像尺寸必须为正')
    if width<=height: nw,nh=224,int(224*height/width)
    else: nw,nh=int(224*width/height),224
    return {'original_size':[width,height],'resized_size':[nw,nh],
            'crop_left':round((nw-224)/2),'crop_top':round((nh-224)/2),'crop_size':224}


def map_response(response: np.ndarray,width: int,height: int) -> tuple[np.ndarray,np.ndarray]:
    if response.shape!=(14,14) or not np.isfinite(response).all(): raise ValueError('需要有限 14x14 响应')
    g=resize_crop_geometry(width,height); nw,nh=g['resized_size']
    heat=F.interpolate(torch.tensor(response,dtype=torch.float32)[None,None],size=(224,224),mode='bilinear',align_corners=False)
    yy,xx=torch.meshgrid(torch.arange(height,dtype=torch.float32),torch.arange(width,dtype=torch.float32),indexing='ij')
    u=(xx+.5)*nw/width-.5-g['crop_left']; v=(yy+.5)*nh/height-.5-g['crop_top']
    visible=(u>=-.5)&(u<223.5)&(v>=-.5)&(v<223.5)
    grid=torch.stack([2*(u+.5)/224-1,2*(v+.5)/224-1],-1)[None]
    values=F.grid_sample(heat,grid,mode='bilinear',padding_mode='border',align_corners=False)[0,0].numpy()
    values[~visible.numpy()]=np.nan
    return values,visible.numpy()


def overlay(image,response,alpha=.45):
    from matplotlib import colormaps
    if not 0<=alpha<=1: raise ValueError('透明度必须在 [0,1]')
    rgb=np.asarray(image.convert('RGB'),dtype=np.float32)/255
    heat,visible=map_response(response,image.width,image.height)
    color=colormaps['inferno']((np.nan_to_num(heat)+1)/2)[...,:3]
    opacity=alpha*visible[...,None]
    return np.uint8(np.clip(rgb*(1-opacity)+color*opacity,0,1)*255),heat
