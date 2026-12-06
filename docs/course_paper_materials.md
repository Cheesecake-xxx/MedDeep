# 课程论文可用的真实技术材料

项目面向医学影像与文本的语义检索及概念响应探索。撰写时须区分第三方预训练模型、自主实现的既有方法、实际训练的轻量头和工程交互；不得将术语组合包装成首次提出的基础模型或临床系统。

```mermaid
flowchart LR
 Q[英文或人工确认的本地翻译] --> T[BiomedCLIP 文本塔]
 I[内置影像或ROI裁剪] --> V[BiomedCLIP ViT图像塔]
 T --> G[512维全局向量]
 V --> G
 G --> N[NumPy全库召回]
 N --> L[候选Token-Patch MaxSim重排]
 V --> P[196个Patch隐藏状态]
 T --> H[文本Token隐藏状态]
 P --> A[Phase3B冻结特征与局部头]
 H --> A
 A --> R[概念响应、训练先验对照]
```

## 模型与公式

BiomedCLIP双塔全局向量使用余弦相似度，实现在 `meddeep/models/biomedclip.py` 和 `meddeep/retrieval/index.py`。Phase2分别训练近恒等残差头 `normalize(z + MLP(z))`，对称InfoNCE为 `L=(CE(S/τ,I)+CE(Sᵀ/τ,I))/2`，实现与筛除重复/近似正例见 `meddeep/models/projection.py`、`meddeep/losses/`、`meddeep/training/`。

Phase3A对每个有效文本Token取196个图像Patch中的最大余弦响应并平均：`MaxSim(Q,V)=1/m Σᵢ maxⱼ cos(qᵢ,vⱼ)`，图像到文本方向定义不同。实现 `meddeep/retrieval/late_interaction.py`；中间投影未经过区域训练，不可仅凭热图宣称可靠定位。扩展库只对全局候选重排。

Phase3B将文本及Patch隐藏态独立映射 `LayerNorm(768) → Linear(256) → GELU → Linear(128)`，冻结双塔；真实框与14×14 Patch相交面积归一化为软目标，空间损失 `−Σᵢ yᵢ log softmax(s/τ)ᵢ`；相关 `meddeep/grounding.py` 和 `meddeep/grounding_features.py`。区域框内部并非逐像素病灶；本系统不预测边界框，不报告BBox IoU。

概念对比用softmax空间分布，比较余弦、`JS(P,Q)=½ KL(P||M)+½ KL(Q||M)`（M=(P+Q)/2）、Top-40 Patch交集比例与峰值距离；类别先验只用Train人工框。实现 `meddeep/concept_contrast.py`。ROI重新编码见 `meddeep/roi_search.py`。两者是实验性分析/交互组合，不声称算法新颖性或临床效果。

## 数据、训练和结果

ROCOv2使用固定seed官方split：Train 5000对、Validation 1000对、Test 9927对，32对演示独立；正式test不参与训练/调参。Phase2两种投影模型各训练7轮，最佳第2轮。完整9927候选Test的Frozen文本→图像R@1/R@5/R@10/MRR为0.301803/0.573789/0.688426/0.428685；InfoNCE为0.289715/0.561197/0.673517/0.416426；Hard为0.292133/0.561096/0.674323/0.418620。图像→文本分别Frozen 0.290219/0.567745/0.685907/0.419565，InfoNCE 0.274705/0.543568/0.662134/0.401362，Hard 0.279339/0.549008/0.667573/0.406481。来源 [完整历史实验](experiments.md)。

NIH框子集使用自定义患者级划分，源图均来自NIH官方分类test，因此不能与原始官方分类协议论文直接比较。Phase3B训练11轮最佳第3轮；独立测试141图像、109患者、155图像-概念对：Pointing从0.025806到0.541935，框内响应质量从0.045881到0.336690。此结果针对该划分、八类固定概念和框级指标；不能声称临床诊断性能。见 [Phase3B实验](phase3b_experiments.md)。

成功、失败及退化案例和数据访问限制见[交付报告](final_report.md)；翻译误例与人工复核缺口见[翻译质量](medical_translation_quality_20261206.md)。ROI实图演示无区域检索相关性真值，不能报告准确率。

## 主要来源

- [BiomedCLIP模型卡](https://huggingface.co/microsoft/BiomedCLIP-PubMedBERT_256-vit_base_patch16_224)。
- [ROCOv2数据集](https://huggingface.co/datasets/eltorio/ROCOv2-radiology)。
- [NIH ChestX-ray14原论文，Wang et al. 2017](https://arxiv.org/abs/1705.02315)。
- [OPUS-MT模型卡](https://huggingface.co/Helsinki-NLP/opus-mt-zh-en)。

参考文献格式和版权要求以原始来源为准；实验数据和模型权重不随源码包分发。
