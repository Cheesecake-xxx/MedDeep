import torch
from torch.nn import functional as F


def symmetric_infonce(text: torch.Tensor, image: torch.Tensor, scale: torch.Tensor,
                      allowed: torch.Tensor | None = None) -> torch.Tensor:
    """[B,D] @ [D,B] -> [B,B] logits；对角配对为正例。

    L_ti = mean_i(-s_ii/tau + logsumexp_j(s_ij/tau))，L_it 对列同理；
    L=(L_ti+L_it)/2。除已知重复/高度疑似正例以外的 batch 样本作负例。
    allowed 的 False 位置从分母排除；不声称保留下来的负例医学上均不相关。
    """
    if text.ndim != 2 or image.shape != text.shape or len(text) < 2:
        raise ValueError("InfoNCE 需要匹配的 [B,D] 图文，B>=2")
    logits = (text @ image.T) * scale
    if allowed is not None:
        if allowed.shape != logits.shape:
            raise ValueError("negative mask 维度不一致")
        keep = allowed.bool().clone()
        keep.fill_diagonal_(True)
        logits = logits.masked_fill(~keep, -torch.inf)
    targets = torch.arange(len(text), device=text.device)
    return (F.cross_entropy(logits, targets) + F.cross_entropy(logits.T, targets)) / 2


def explicit_negative_loss(query: torch.Tensor, positive: torch.Tensor,
                           negative: torch.Tensor, scale: torch.Tensor,
                           valid: torch.Tensor) -> torch.Tensor:
    """额外困难负例分类：[B,D]、[B,D]、[B,K,D] -> [B,1+K]。

    正例置于第 0 列；已在 in-batch 中出现的困难负例由 valid 去除，
    避免同一负例在辅助项内重复强化。没有有效负例的行损失为 0。
    """
    positives = (query * positive).sum(-1, keepdim=True) * scale
    # 先缩放再 mask，避免可学习 scale 的梯度出现 0 * (-inf) -> NaN。
    negatives = (torch.einsum("bd,bkd->bk", query, negative) * scale).masked_fill(~valid, -torch.inf)
    logits = torch.cat([positives, negatives], dim=1)
    return F.cross_entropy(logits, torch.zeros(len(query), device=query.device, dtype=torch.long))
