# MedDeep 论文事实清单

资料核对日期：2026-12-06。仅整理已有证据，不是新增实验；正文写作前逐项核对。不同实验各自的总体、样本单位和划分不得混用。

## 贡献归属

| 类别 | 已核实事实 | 证据 |
|---|---|---|
| 第三方模型 | BiomedCLIP 冻结双塔，PubMedBERT 文本编码器、ViT-B/16 图像编码器和预训练投影；OPUS-MT 用于本地中译英 | [README](../../README.md)、[模型卡](https://huggingface.co/microsoft/BiomedCLIP-PubMedBERT_256-vit_base_patch16_224) |
| 既有思想、自主实现 | 残差投影、对称 InfoNCE、困难负例、Token-Patch MaxSim、空间软标签监督、坐标映射；不声称首创 | [贡献边界](../contributions.md)、`meddeep/models/projection.py`、`meddeep/losses/contrastive.py`、`meddeep/retrieval/late_interaction.py`、`meddeep/grounding.py` |
| 自主训练 | Phase 2 两套全局图文投影头，Phase 3B 独立局部双头；基础编码器均冻结 | [实验记录](../experiments.md)、[Phase 3B](../phase3b_experiments.md) |
| 系统设计 | 数据与模型签名隔离、NumPy 精确检索、候选级重排、ROI 裁剪重编码、界面与本地翻译确认、训练集空间先验对照 | [架构](../architecture.md)、[产品验收](../product_enhancement.md)、`meddeep/workspace.py`、`meddeep/roi_search.py`、`meddeep/concept_contrast.py` |

## 数据集和隔离

- ROCOv2 官方源划分 Train 59,958、Validation 9,904、Test 9,927；Phase 2 固定种子及去污染协议后实际 Train 5,000 / Validation 1,000 / 官方 Test 9,927。官方 Test 不参与训练、负例挖掘和调参；记录初次审计后替换的 Train 5 项、Validation 3 项，见 [正式协议](../phase2_protocol.md) 与 [实验](../experiments.md)。预训练集与 ROCO 文章来源重叠未能完全排除。
- 产品 32 对是独立演示库；标准 1,000 是既有 Train 的种子抽样，扩展 5,000 是既有 Train。它们是可交互图库，不是独立验证集或测试集；候选局部重排不等同全库 Local 评价。[产品说明](../product_enhancement.md)
- NIH 区域子集 880 图、984 框、726 患者，8 类；原图来自 NIH 官方分类 test。项目自定义患者级定位划分 Train 508 患者/609 图/680 图像—概念对，Validation 109/130/149，Test 109/141/155；患者、图像 ID 和跨划分图像 SHA 无交叉。它不是官方分类测试协议，也不是 155 名患者。[Phase 3B](../phase3b_experiments.md)

## 模型、训练与环境

| 项目 | 可核对事实 |
|---|---|
| 基础模型 | 195,902,721 参数；全局特征 512 维；冻结；局部原始文本及视觉隐藏状态 768 维，图像 196 个 Patch、14×14 |
| Phase 2 | 两套各 525,825 可训练参数；图文头 512→256→512；RTX 5060 Laptop 8GB、PyTorch 2.9.1+cu128，batch 64、AdamW 1e-4，各训练 7 轮、最佳第 2 轮 |
| Phase 3B | 图文独立 LayerNorm(768)→Linear(256)→GELU→Dropout→Linear(128)，共 462,592 可训练参数；GPU 训练 11 轮、最佳第 3 轮，batch 32、AdamW 0.001，Validation 空间交叉熵选模 |
| CPU | Python 3.11，torch 2.8.0+cpu，torchvision 0.23.0；CPU 与 CUDA 均有真实推理验收，勿把系统环境误称训练环境 |

依据 [README](../../README.md)、[训练记录](../experiments.md)、[区域实验](../phase3b_experiments.md) 和 `outputs/phase3b/alignment/history.json`。

## 正式结果：全量候选库检索

ROCOv2 Test 的 9,927 查询均在相应完整 9,927 候选中排序。R@K 和 MRR 下表均为 0–1 数值：

| 模型 | 方向 | R@1 | R@5 | R@10 | MRR |
|---|---|---:|---:|---:|---:|
| Frozen | 文→图 | .301803 | .573789 | .688426 | .428685 |
| InfoNCE | 文→图 | .289715 | .561197 | .673517 | .416426 |
| Hard Negative | 文→图 | .292133 | .561096 | .674323 | .418620 |
| Frozen | 图→文 | .290219 | .567745 | .685907 | .419565 |
| InfoNCE | 图→文 | .274705 | .543568 | .662134 | .401362 |
| Hard Negative | 图→文 | .279339 | .549008 | .667573 | .406481 |

两套训练头均未超过冻结模型；下降原因只能提出假设，不能写成经过消融证明的结论。[原始结果](../experiments.md)

## Phase 3A：局部匹配的负结果

1,000×1,000 Validation：Frozen 全局双向 R@1 为 .607/.572；全库局部 MaxSim 为 .413/.343。K=10、α=.75 的最佳非平凡融合为 .600/.582，双向 MRR 为 .718500/.704079，对比全局 .722784/.704276。2,000 次查询级配对 Bootstrap 未满足预先设定的双向增益门槛；未校正多重比较、未按患者聚类。其 Test 未启用。正确配对与随机错配可区分，不等同困难候选排序增益或定位有效性。[完整记录](../phase3a_experiments.md)

时间顺序：Phase 3A 当时按门禁停止；后经用户另行授权，Phase 3B 使用另一数据集与区域监督任务开展训练，不能写作 Phase 3A 在原门禁下成功进入训练。

## Phase 3B：固定概念区域响应

独立 Test 155 图像—概念对：未监督→监督 Pointing 2.58%→54.19%，框内响应质量 4.59%→33.67%，最高 40/196 Patch 的区域覆盖 10.87%→82.72%；固定中心点 Pointing 为 20%。Pointing 判断响应峰值 Patch 中心是否落入同类别人工框。Top20 指约 20% Patch，即 40 格，不是 20 格。没有预测框，不报告边界框 IoU；百分比是该任务样本比例而非诊断率。[实验和逐类结果](../phase3b_experiments.md)、`outputs/phase3b/evaluation.json`。

失败及异质性需保留：测试集 Nodule 12 对 Pointing 25%，Atelectasis 33 对 27.27%，Pneumothorax 15 对 33.33%；Cardiomegaly 22 对为 100% 不代表临床可靠。未排除固定解剖位置先验、多中心泛化和开放词汇能力。

## 未验证及限制

- ROI 为真实裁剪后编码，只有代表性样例，无独立 ROI 相关性标注，不能报告检索准确率或声称改善。
- 14 类概念中 Atelectasis、Cardiomegaly、Effusion、Infiltration、Mass、Nodule、Pneumonia、Pneumothorax 支持区域监督；另六类仅全局检索，不保证图库覆盖。
- 中文翻译需要人工医学核对；56 条模板不是经过独立医学审核的测试集，词面保护不证明否定作用域正确，存在“Consider gravity”等误译。[质量报告](../medical_translation_quality_20261206.md)
- 空间先验和多概念对比只做单例真实验证；未标注不等于阴性。特征缓存 CPU/GPU 一致性仅抽查 32 个真实对，不可称全量数值重算。[产品验收](../product_enhancement.md)
- 系统面向教学与研究，不用于临床诊断；源代码当前保留所有权利，公开可访问不等于已经授予开源许可证。[LICENSE](../../LICENSE.md)
