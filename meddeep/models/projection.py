"""自主残差双投影：冻结 embedding -> 可训练小头 -> 单位球面。

每路输入 [B,512]，隐藏 [B,H]，输出 [B,512]。最后线性层零初始化，
初始输出严格等于 normalize(x)，避免随机 MLP 覆盖预训练的跨模态对齐。
loss 梯度经点积、L2 归一化、残差加法传至 MLP。第一步末层有梯度，
其权重仍为零时前层梯度为零；末层更新后前层开始学习，这是预期行为。
原始编码器不在此模型中，输入是已缓存无梯度的真实特征。
"""
import math
import torch
from torch import nn
from torch.nn import functional as F


class ResidualProjectionHead(nn.Module):
    def __init__(self, dim: int = 512, hidden_dim: int = 256, dropout: float = 0.1):
        super().__init__()
        if dim < 1 or hidden_dim < 1 or not 0 <= dropout < 1:
            raise ValueError("投影维度必须为正，dropout 位于 [0,1)")
        self.mlp = nn.Sequential(nn.Linear(dim, hidden_dim), nn.GELU(), nn.Dropout(dropout), nn.Linear(hidden_dim, dim))
        nn.init.zeros_(self.mlp[-1].weight)
        nn.init.zeros_(self.mlp[-1].bias)

    def forward(self, features: torch.Tensor) -> torch.Tensor:
        return F.normalize(features + self.mlp(features), p=2, dim=-1)


class DualResidualProjection(nn.Module):
    def __init__(self, hidden_dim: int = 256, dropout: float = 0.1,
                 temperature: float = 0.05, learn_temperature: bool = True,
                 text_hidden_dim: int | None = None, image_hidden_dim: int | None = None,
                 text_dropout: float | None = None, image_dropout: float | None = None):
        super().__init__()
        if temperature <= 0:
            raise ValueError("temperature 必须为正")
        self.text_head = ResidualProjectionHead(hidden_dim=hidden_dim if text_hidden_dim is None else text_hidden_dim, dropout=dropout if text_dropout is None else text_dropout)
        self.image_head = ResidualProjectionHead(hidden_dim=hidden_dim if image_hidden_dim is None else image_hidden_dim, dropout=dropout if image_dropout is None else image_dropout)
        self.logit_scale = nn.Parameter(torch.tensor(math.log(1 / temperature)), requires_grad=learn_temperature)

    def scale(self) -> torch.Tensor:
        # 限制等效温度在 [0.005,0.5]，避免梯度/指数溢出。
        return self.logit_scale.clamp(math.log(2), math.log(200)).exp()

    def forward(self, text: torch.Tensor, image: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        return self.text_head(text), self.image_head(image)
