# Phase 3 前三项审计与可行性

项目新定位：MedDeep: Fine-grained Medical Vision-Language Retrieval and Grounding System。本轮仅完成用户要求先汇报的第 1–3 项，未开始 MaxSim、局部监督训练或定位评价。

## 真实模型接口与输出

实际 OpenCLIP=2.32.0、timm=1.0.15、transformers=4.48.3；CPU torch=2.8.0+cpu / torchvision=0.23.0+cpu，GPU torch=2.9.1+cu128 / torchvision=0.24.1+cu128。从项目相同官方权重加载，未覆盖任何基础权重或历史 checkpoint。

文本通过 `model.text.transformer(input_ids, attention_mask).last_hidden_state` 获取，而不是只调用最终 encode_text。实际为 [4,256,768]，其中前三条为真实 ROCO 图注，第四条为否定词测试查询，不是新造的图文配对。有效 token 数为 6、25、13、5。CLS、SEP、padding 由 tokenizer 标记排除；纯标点不参与有效特征；no、or、短词、数字和 WordPiece 保留，保存 token offsets 用于后续短语选择。隐藏状态仍保留完整序列，mask 单独保存。

文本 BERT embedding LayerNorm 与最后 Transformer output LayerNorm 的 eps 均 1e-12。实际 pooler 为 ClsLastHiddenStatePooler。官方全局文本投影为无 bias 的 768→640→512 MLP，中间 GELU；它原本作用于 CLS，逐 Token 套用只可当待验证的未训练基线候选。

图像通过 `model.visual.trunk.forward_features(inputs)` 得到 [3,197,768]。唯一 prefix 是 CLS，移除后 [3,196,768]，网格 14×14、patch=16。序列经过 ViT 最终 `trunk.norm`（LayerNorm eps=1e-6）；norm_pre 与 fc_norm 为 Identity。全局路径随后 `trunk.forward_head(sequence)` 取全局特征，再由 visual.head 的无 bias 768→512 Linear 投影。没有假设 `forward_intermediates` 或 output_tokens 一定提供正确去特殊 Token 结果。

实际使用相同 batch 重建文本 CLS 投影和视觉 pooling+projection，并与原 encode_text/encode_image 比较：CPU/GPU 两端最大绝对误差均为 0。说明所审计路径确实来自当前全局模型。

保存原始 768 维、L2 单位化 768 维和预训练全局投影外推的 512 维特征。两路都是 768 维并不意味着坐标语义一致；512 维外推也未受局部区域监督。Phase 2 残差投影完全未复用。当前没有定位分数、定位提升或医生标注评价结论。

## 空间坐标与缓存

`outputs/phase3/audit/{cpu,cuda}/intermediate_features.npz` 包含真实特征、有效 mask、token ID/offset、图像 ID 和 196 个 Patch 的边界坐标；同目录 report.json 保存来源模型签名、版本、实际架构与预处理。

索引 k=row×14+col，对应预处理后 224×224 图像上的 [16col,16row,16(col+1),16(row+1)]。原预处理为等比 Resize 短边到 224 + CenterCrop；不能把网格直接拉伸回原始图并当作正确原图坐标。下一步必须显式保存裁剪/缩放几何，审计框或分割标注在裁剪后的保留区域，避免把丢失的边缘区域虚构为可见。

这些是审计产物，不是批量候选库缓存系统。后续缓存需绑定图像内容、模型、提取层、tokenizer、预处理及坐标变换版本。

## 合法数据访问核实

### MS-CXR 1.1.0

官方：https://www.physionet.org/content/ms-cxr/1.1.0/

需 credentialed user、CITI Data or Specimens Only Research 培训以及签署该项目 DUA；本轮未登录、未签署、未下载受限文件，不能声称已获得访问权。标注是 COCO JSON/CSV 的句子—框配对；图像需另外从 MIMIC-CXR/MIMIC-CXR-JPG 获取，对应图像访问也要满足要求。官方推荐患者级 70:15:15 划分，列出 train/val/test 817/169/176 个 annotation pairs。实际文件 schema、坐标和 ID 必须在合法取得后再次校验，网页说明不等于已验证下载文件。

若合法访问具备，这是最贴合短语 grounding 的路线；按患者划分保留官方独立 Test。未来可做 pointing、框 IoU 和短语到图像检索，但尚未计算任何指标。

### CheXlocalize 合法备用

当前官方入口：https://aimi.stanford.edu/datasets/chexlocalize

规范下载地址：https://stanford.redivis.com/datasets/efx9-5nspnbb4b

仓库：https://github.com/rajpurkarlab/cheXlocalize

官方描述为 10 类病变的医生分割与代表点，来源 CheXpert validation/test，234/668 张影像（200/500 患者）。它不提供与 MS-CXR 相同的自由短语—框监督。应采用疾病类别文本提示，分割优先报告 mask IoU 与 pointing；若由分割派生框，必须标注为派生框。

仓库旧下载指引要求 StanfordAIMI 账号、登记并同意条款；新官网已指向 Redivis，但网页动态内容未能读取，因此未核实当前完整数据授权流程，也未认定数据可匿名自由下载。代码 MIT 不等于影像许可。公开 sample 可作为格式调试候选，不能从几张示例构造正式独立训练/验证/测试结果；本轮未将其作为替代训练集或绕过门户。该数据本身只有验证/测试来源，不可偷偷用 test 训练；合法获取后需从可训练的非测试患者中固定再划验证子集，并如实标注偏离原用途及小样本局限。

## 当前决策与下一步

接口提取在 CPU/GPU 可行；局部语义对齐与定位有效性尚未验证。后续可先做未训练 Late Interaction 的工程基线，明确它只是相似度响应；受监督局部头训练依赖合法取得的真实区域标注。当前工作区没有已验证可用于该阶段完整实验的区域数据。

另：现有正式配置实际使用 NumPy 精确索引，不应沿用“FAISS 已完成验证”的前提。保留兼容接口；本轮不额外安装或宣称通过 FAISS 验收。

复现：

```powershell
.\.venv\Scripts\python.exe -m scripts.audit_local_features --device cpu
.\.venv-gpu\Scripts\python.exe -m scripts.audit_local_features --device cuda
.\.venv\Scripts\python.exe -m pytest tests/test_local_feature_audit.py -q
```
