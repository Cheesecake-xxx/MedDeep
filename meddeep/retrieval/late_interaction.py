"""独立 MaxSim；输入已归一化的 Token/Patch，不涉及全局投影训练权重。"""
import torch
from torch.nn import functional as F


def interaction(text: torch.Tensor, patches: torch.Tensor, mask: torch.Tensor,
                weights: torch.Tensor | None = None) -> dict:
    """成对/广播 batch：[B,M,D] 与 [B,N,D] -> [B,M,N]。

    文本查询：有效 Token 的 max_patch 均值；图像查询：每个 Patch 的
    max_valid_token 均值。两种方向不相同，均不表示临床相关性。
    """
    if text.ndim!=3 or patches.ndim!=3 or text.shape[-1]!=patches.shape[-1] or mask.shape!=text.shape[:2]:
        raise ValueError("Token/Patch/mask 形状不匹配")
    if not mask.bool().any(-1).all() or patches.shape[1]==0:
        raise ValueError("每条查询至少需要一个有效 Token 和 Patch")
    if not torch.isfinite(text).all() or not torch.isfinite(patches).all():
        raise ValueError("特征必须有限")
    scores=F.normalize(text,dim=-1) @ F.normalize(patches,dim=-1).transpose(-1,-2)
    valid=mask.bool()
    w=valid.to(scores.dtype) if weights is None else weights*valid
    if not torch.isfinite(w).all() or (w<0).any() or (w.sum(-1)<=0).any():
        raise ValueError("Token 权重必须有限、非负且有效权重和为正")
    token_values,token_patch=scores.max(-1)
    patch_values,patch_token=scores.masked_fill(~valid.unsqueeze(-1),-torch.inf).max(-2)
    return {"matrix":scores,"text_to_image":(token_values*w).sum(-1)/w.sum(-1),
            "image_to_text":patch_values.mean(-1),"token_best_patch":token_patch.masked_fill(~valid,-1),
            "patch_best_token":patch_token}


def rerank(global_scores,local_scores,k: int,alpha: float):
    """严格先全局 top-k，再融合；未召回项按原全局顺序排在候选后。"""
    import numpy as np
    if not 0<=alpha<=1 or k<1 or global_scores.shape!=local_scores.shape:
        raise ValueError("无效融合配置")
    result=[]
    for g,l in zip(global_scores,local_scores):
        order=np.argsort(-g,kind="stable"); selected=order[:k]
        fused=alpha*g[selected]+(1-alpha)*l[selected]
        selected=selected[np.argsort(-fused,kind="stable")]
        result.append(np.concatenate([selected,order[k:]]))
    return np.asarray(result)
