# MedDeep 学习与面试指南

最终名称：MedDeep：基于视觉语言模型与细粒度跨模态对齐的医学多模态智能系统。建议打开代码和真实日志讲解，不把模块名当作创新点。下列代码链接相对本仓库，数值来自 [真实证据摘要](evidence/experiment_summary.json)；本轮没有新增训练。

## 1. 为什么选择视觉语言模型

医学检索需要把图像和自然语言放到可比较空间。双塔模型能事先缓存图像/图注特征，在线只编码查询并做点积，适合本地CPU与8GB显卡。BiomedCLIP已有医学图文预训练基础，避免从少量课程数据训练大型编码器。

这是一项工程和实验选择，不是证明所有医学任务都应使用VLM。配对检索不等于诊断，预训练PMC图文也可能与ROCO重叠。代码：[BiomedCLIPEncoder](../meddeep/models/biomedclip.py)、[RetrievalService.search](../meddeep/retrieval/service.py)。自测：为什么缓存后图像搜文不必每次运行ViT？因为查询图像已在内置库中，直接读取其对应特征。

## 2. BiomedCLIP实际结构

本项目的固定模型是PubMedBERT文本塔与ViT-B/16视觉塔，各自有预训练投影映射到512维，再L2归一化。文本最大256 token、CLS池化用于原全局编码；图像224输入、14×14 Patch加CLS。基础参数实测195,902,721，完全由官方提供，项目没有从头训练它。

读取 [模型加载代码](../meddeep/models/biomedclip.py)和 [实际接口审计](phase3_feasibility.md)。自测：两边隐藏态都是768维是否说明语义已对齐？不是，同维数不等于同空间；只能通过训练/评价验证。

## 3. Transformer与ViT怎样提取特征

文本先WordPiece切分，再由注意力与前馈层形成上下文隐藏态。注意力可写为softmax(QKᵀ/√d)V，多头学习不同投影；Q/K/V不是本项目检索中最终的查询向量/库向量。ViT把224图切成196个16×16块，加入位置与CLS，通过Transformer混合局部与全局信息。

实际提取用`model.text.transformer(...).last_hidden_state`与`model.visual.trunk.forward_features`，视觉去`num_prefix_tokens`后196×768；LayerNorm/投影位置以真实架构审计为准。代码：[audit_local_features](../scripts/audit_local_features.py)、[LocalFeatureStore](../meddeep/models/local_features.py)。自测：为什么要保留Patch索引？因为k=14r+c决定响应对应哪一个图像区域。

## 4. 对称InfoNCE数学

归一化文本t_i、图像v_j，logits S_ij=t_i·v_j/τ。Text→Image损失为L_t=-1/B Σ_i log(exp S_ii/Σ_j exp S_ij)，反向L_i对列做同样计算，L=(L_t+L_i)/2。正配对在对角线上，batch中其他有效项提供负例；温度控制分布尖锐度，不是诊断置信度。

代码：[symmetric_infonce](../meddeep/losses/contrastive.py)、[DualResidualProjection](../meddeep/models/projection.py)。从CE梯度p-y推到logits，再通过点积、归一化和MLP反传。自测：batch内准确率能否替代全库Recall？不能，32个候选和9,927个候选难度完全不同。

## 5. Hard Negative Mining作用与风险

容易的错配很快失去梯度，困难负例让模型区分相似描述/影像。本项目仅在Train内按真实冻结特征挖top候选，并过滤正确配对、相同ID、重复/高度疑似正例和已知来源/概念风险。没有从Validation或Test挖负例。

医学相似样本可能都相关，最相似错配不一定是真负例；过滤只能降低风险，不能制造完整临床真值。代码：[negative_mask、mine_hard_negatives](../meddeep/training/mining.py)、[explicit_negative_loss](../meddeep/losses/contrastive.py)。自测：为什么C未必优于B？挖掘噪声及损失权重可能破坏预训练语义。

## 6. Phase2为什么没超过原模型

Train5,000、Validation1,000、Test9,927；两个全局头各525,825参数，各训练7轮、最佳第2轮。全Test文本→图像R@1：Frozen30.18%、InfoNCE28.97%、Hard29.21%；反向29.02%、27.47%、27.93%。这些负结果保留，默认仍Frozen。

合理假设包括小样本与原预训练语义不匹配、图文只有单一配对而相关性不完备、假负例、过拟合或残差投影改变全局几何。没有做充分因果消融，不能把其中一个说成已证明原因。代码：[train_projection](../meddeep/training/engine.py)，日志：[B](evidence/phase2_infonce_history.json)、[C](evidence/phase2_hard_history.json)。自测：可否换Test找提升？不可以。

## 7. 全局向量和Token-Patch区别

全局检索把整句/整图压缩为一个512向量，适合快速召回；Token/Patch保留多个向量，能观察不同词与不同区域的响应，但需要更多内存和计算。每个局部向量经过Transformer后也有全局上下文，不能把它等同于纯局部感受野。

Phase3A将各自预训练投影外推至局部，512维向量归一化；原768余弦仅诊断，不默认天然对齐。代码：[LocalFeatureStore.get_many](../meddeep/models/local_features.py)。自测：为什么不能把Phase2全局残差头直接套到Patch？它只在全局特征分布上训练，没有区域监督或接口有效性保证。

## 8. MaxSim与Late Interaction

矩阵A_ij=cos(q_i,p_j)。Text→Image MaxSim为1/m Σ_i max_j A_ij；Image→Text本项目定义为1/n Σ_j max_i A_ij，有效mask排除padding/特殊token，保留否定词与子词。两方向不是简单转置后数值相同。可选权重必须正确归一化。

第一阶段原Global召回K，第二阶段用局部交互重排，融合αS_global+(1-α)S_local；α仅在原Validation选择，交互页面的参数只影响演示。代码：[interaction、rerank](../meddeep/retrieval/late_interaction.py)、[Workspace.compare](../meddeep/workspace.py)。自测：融合能找到第一阶段未召回的图像吗？不能，其上限受候选召回约束。

## 9. Phase3A为何没有可靠检索增益

Validation1,000×1,000：Global双向R@1=.607/.572，Local=.413/.343；最佳非平凡K10/α.75为.600/.582，MRR仍未超过基线。查询级配对Bootstrap的增量区间跨0，按门禁不打开Phase3A Test、不为检索继续训练。

可能解释包括预训练投影只对齐池化全局特征、局部响应背景偏置、MaxSim被偶然高分Patch主导、子词计权和文本长度偏差；这些是假设。配对/随机错配区分好不代表医生区域对齐。证据：[完整报告](phase3a_experiments.md)、[evaluate_maxsim](../scripts/evaluate_maxsim.py)。自测：为何某个演示排名改善不推翻总体结论？因为个案不能替代独立统计比较。

## 10. Phase3B局部网络

冻结768维文本/视觉隐藏态，分别经过LayerNorm→Linear768,256→GELU→Dropout.1→Linear256,128，再L2归一化。两个头共462,592参数，和Phase2头独立。有效Token余弦均值产生196格响应，固定温度.07做空间softmax。

八条英文类别提示来自真实NIH发现类别，不是医生报告；原始BiomedCLIP仍负责Global检索。代码：[LocalAlignment.forward](../meddeep/grounding.py)、[GroundingStore](../meddeep/grounding_features.py)，实际配置：[phase3b.json](../configs/phase3b.json)。自测：为什么不是训练更大的模型？小数据/8GB环境下先冻结特征、训练可解释的小模块更可控。

## 11. 从框到Patch监督

框坐标是NIH1024图上的xywh，不是采集元数据original_width/height坐标。先按真实Resize/CenterCrop正变换，对同概念多个框取连续几何并集。c_j=area(Patch_j∩B)/256，Y_j=c_j/Σc。部分重叠形成软标签，重叠框不重复计数，裁剪完全不可见则拒绝。

代码：[patch_coverage、union_area](../meddeep/grounding.py)、[box_to_crop](../meddeep/data/regions.py)、[坐标单元测试](../tests/test_grounding.py)。自测：可否把框内每个像素当成异常？不可以，框是粗定位标注，正常组织也可能被包含。

## 12. 局部损失与反向传播

P_j=softmax(s_j/τ)，空间CE=-ΣY_j logP_j。对空间logits导数P_j-Y_j，再经过Token均值、点积、L2归一化、MLP更新两个头。缓存输入不求梯度；未标注类别不进入该图监督，不标作负类。空间归一化把质量推向框，不证明框外正常。

实际AdamW lr.001、cosine scheduler、batch32、裁剪1、patience8。GPU训练11轮，Validation CE最优第3轮；后面训练损失下降而验证变差，早停保留第3轮。代码：[spatial_loss](../meddeep/grounding.py)、[训练主循环](../scripts/train_nih_alignment.py)，[真实11轮日志](evidence/phase3b_history.json)。自测：验证时为什么用eval和inference_mode？分别关闭dropout与梯度记录，保证稳定评价且节约内存。

## 13. 为什么冻结与缓存

冻结降低过拟合风险和显存开销，能把约1.96亿参数的特征提取与46.26万参数局部学习拆开。GPU真实提取880图约50.65秒，正式轻量头训练调用约12.75秒，二者计时范围不同，不能伪装成完整大模型训练耗时。

缓存键绑定图像SHA、模型/预处理与runtime，原始全局、全局投影、局部隐藏态分开，不覆盖基线；特征ID必须与样本清单一致。代码：[GroundingStore.key](../meddeep/grounding_features.py)、[Workspace.features/query](../meddeep/workspace.py)。自测：何时必须重建缓存？图像、提示/图注、模型权重或预处理发生相关变化时。

## 14. 怎样避免患者泄漏

NIH880图来自726患者，原本全属官方分类test；重新构造自定义患者级Train508/Val109/Test109，图像609/130/141，监督对680/149/155。固定seed42，仅看类别元数据平衡分布，同患者全部图像只在一组，检查图像ID与跨组SHA。

这不是原NIH官方分类协议，不能与沿用原协议的论文公平比较。测试患者不训练，Validation选模型，Test只在方案锁定后评价。代码：[split_nih_regions](../scripts/split_nih_regions.py)、[patient_split_check](../meddeep/data/regions.py)、[load_training_data](../scripts/train_nih_alignment.py)。自测：按图像随机分组为何不够？同患者不同检查可能携带相近解剖/设备等线索。

## 15. 正确理解定位指标

Pointing是峰值Patch中心逆映射后是否落入真值框。框内质量ΣP_jc_j；top20覆盖是最高40格覆盖的框并集面积/总框面积。后两者都不是IoU。没有预测框，就没有BBox IoU；插值只平滑展示，不提高14×14真实分辨率。

Test155对：Pointing2.58%→54.19%，中心点20%；框内质量4.59%→33.67%，top20覆盖10.87%→82.72%。这是109患者的141图，可一图多概念，不是155位独立患者。代码：[pointing_hit、localization_metrics](../meddeep/grounding.py)、[锁定评价脚本](../scripts/evaluate_nih_alignment.py)，[逐类报告](phase3b_experiments.md)。自测：为什么大框更易命中？随机/中心位置也更可能落入，所以需看面积、基线和类别差异。

## 16. 局限性与未来改进的边界

当前中文自由文本未验证；ROCO预训练重叠未完全排除；Phase2未超过Frozen；Phase3A无可靠检索增量；NIH只有8类框而非自由短语，小样本/单中心/粗框/14×14影响结节等小区域。心脏增大22例全中不能当100%临床能力，结节25%、肺不张27.27%、气胸33.33%仍弱；解剖位置先验贡献未充分分离。

如果未来另行授权研究，可考虑更细分辨率、真实区域标注、患者级外部验证和概念特异性诊断，但本项目核心开发已结束，不将这些写成已实现功能或继续启动实验。真实成功与失败见 [案例报告](phase3b_experiments.md)，软件边界见 [最终交付](final_report.md)。自测：如何概括个人贡献？“基于预训练基础模型，自主实现并训练轻量适配模块，完成严格数据协议、负结果分析与可交互软件”，而不是“提出新的医学基础模型”。

## 参考阅读

[Transformer](https://arxiv.org/abs/1706.03762)、[ViT](https://arxiv.org/abs/2010.11929)、[CLIP](https://arxiv.org/abs/2103.00020)、[InfoNCE/CPC](https://arxiv.org/abs/1807.03748)、[ColBERT Late Interaction](https://arxiv.org/abs/2004.12832)、[BiomedCLIP官方模型与引用](https://huggingface.co/microsoft/BiomedCLIP-PubMedBERT_256-vit_base_patch16_224)、[NIH论文](https://arxiv.org/abs/1705.02315)。项目采用这些既有思想，不宣称发明相应算法。
