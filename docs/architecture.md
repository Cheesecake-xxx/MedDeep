# 系统架构与算法

## 产品库与局部查询（2026-12）

三库均用原始冻结BiomedCLIP：32对旧演示、Train中seed42抽取1000、既有5000；以环境模型签名分开存储产品缓存，继续调用原有ID/manifest/特征校验。CPU跨运行时迁移前做真实32样本数值审计并记录来源摘要；GPU同签名直接验证复制。筛选仅对图注明示类型作保守推断；候选级MaxSim在标准/扩展库先全局召回再只处理Top候选。

ROI裁剪使用原图像素，重新调用冻结图像塔及其预处理，查询同库图像/文本索引；全图与ROI共用相同索引。Patch聚合未通过验证，未集成。14类注册表中仅原八类支持已训练的区域监督头。定位页对比2–4个真实概念响应，训练先验只由Train真实人工框构建；不把缺失标注解释为阴性。具体限制见[产品验收](product_enhancement.md)。

```mermaid
flowchart LR
  Q[文本或确认的本地翻译] --> G[冻结双塔]
  I[全图或用户ROI] --> G
  G --> S[32 / 1000 / 5000 全局索引]
  S --> C[候选级 MaxSim]
  G --> P[文本Token / 视觉Patch]
  P --> H[独立局部双头与概念响应]
  B[Train真实框] --> R[类别空间先验]
  H --> R
```

以下为历史阶段架构记录。

## 最终产品架构

最终名称：MedDeep：基于视觉语言模型与细粒度跨模态对齐的医学多模态智能系统。英文：MedDeep: Medical Multimodal Intelligence System with Fine-grained Vision-Language Alignment。

```mermaid
flowchart LR
  Home[首页与三个演示] --> Search[多模态检索]
  Home --> Ground[医学概念区域响应]
  Home --> Explore[专业探索 / 模型中心]
  Search --> Global[冻结BiomedCLIP 512维双塔]
  Global --> Cache[版本化原始与投影缓存]
  Cache --> Exact[NumPy精确检索]
  Exact --> Late[实验性Token-Patch重排]
  Global --> Tokens[文本Token / 视觉196 Patch]
  Tokens --> Local[独立区域监督小MLP]
  Local --> Ground
  Tokens --> Explore
  Reports[真实历史报告与训练曲线] --> Explore
```

Phase4只改变产品编排：统一样式、首页入口、专业参数折叠、预设真实成功/失败/退化案例、只读启动检查和公开打包。服务、数学、权重、实验配置与缓存协议不变。首页不提前载入模型；选择功能后按需创建资源。更多职责见 [目录说明](repository_map.md)。

## Phase 3B 独立区域监督链路

`公开NIH原CSV/FAQ → 880个ID选择下载 → 字段/许可/框坐标核验 → 固定患者级自定义划分 → 冻结BiomedCLIP局部隐藏态缓存 → 少样本smoke → 双MLP空间CE训练 → Validation选模 → checkpoint/协议锁定 → 独立Test → GroundingService → 第六页`。

`meddeep/grounding.py`负责矩形并集、Patch覆盖、软标签、独立双头和响应指标；`grounding_features.py`负责隐藏态与预训练512维对照缓存；`grounding_service.py`限制八个概念并校验权重/划分契约；`grounding_ui.py`负责真实热图与人工框显示。原检索服务与Phase2头未改。UI按设备缓存服务，复用已有冻结编码器，局部响应内存缓存最多64个图像—概念对，Patch内存最多32图。

区域目录与所有历史数据分离。图像特征缓存键绑定JPEG SHA、模型runtime签名及提取/精度版本，磁盘float16隐藏态[196,768]及预训练对照[196,512]，计算float32；文本缓存绑定固定提示内容、模型与提取版本。跨CPU/GPU环境不会覆盖旧索引。训练只读取train/validation特征，Test特征可事先用完全冻结编码器提取，但不参与训练或选模。

新模型两个独立 `LayerNorm(768) → Linear(768,256) → GELU → Dropout(.1) → Linear(256,128)`，分别归一化后得到[B,L,128]/[B,196,128]。有效Token的余弦响应均值除以固定温度.07，在空间196格softmax，优化真实框并集覆盖面积分布的交叉熵。没有全局残差相加或Phase2权重复用；原始检索的512维空间不变。

图像坐标为1024镜像像素，metadata的original_width/height不能代替框所用尺寸。监督正变换与显示逆变换共享Resize/CenterCrop几何；矩形并集避免重叠框重复计数，裁剪不可见样本在数据阶段拒绝。输出没有预测框，因此只报告Pointing、空间质量和区域覆盖，不报告BBox IoU。所有新产物独立保存，详见 [实验报告](phase3b_experiments.md)。

## Phase 3A.5 产品层

`workbench.py → Workspace → 原 RetrievalService / LocalFeatureStore / interaction / responses`。界面只有产品编排，旧 `app.py`、`local_app.py` 和全局排序数学不变。页面采用统一导航与设备选项；Session State 分开保存输入草稿、已提交查询上下文、检索结果与响应结果，Token 控件键绑定图像、文本和设备，防止切换片段或页面后显示错误上下文。

Global使用原始512维单位向量和NumPy精确内积，仍支持原来的三种基础检索及图文联合检索。原始/InfoNCE/Hard模型按需载入，投影特征独立保存。局部只定义文本↔图像，不凭空定义图像↔图像Token分数。

Local MaxSim 对32张演示库全排序，复用Phase3A的预训练局部投影外推与mask。融合先用原始Global召回候选，再计算 `alpha*global+(1-alpha)*local` 排序；候选数实际至少Top-K，结果上下文显示实际数值。融合/局部分数未经校准，只展示各自原值与相对Global的名次变化。这里的交互参数不修改正式实验配置、模型或封存Test。

Streamlit cache_resource按设备复用Workspace；内存局部缓存按规范样本ID复用，磁盘键包含完整记录内容/模型签名/提取版本，不能把带排名/分数的结果行写入缓存键。查询缓存最多64条。首次局部全库比较可能需要批量编码32对，随后页面切换、Token选择和透明度调整不重复编码。不同依赖运行时签名的全局特征写入 `indexes/workbench/<signature>/train`，不覆盖CPU基线。

热图使用真实矩阵选定Token的均值，不对显示值伪造拉伸。固定余弦[-1,1]色阶，先将14×14响应插值到224×224，再按实际短边Resize和CenterCrop几何逆映射到原图；裁剪外区域保持原图。框的边缘坐标映射与热图的像素中心采样分别实现，分割采用最近邻，避免改变离散标签。它们不构成医学区域有效性的证据。

未来区域数据接口位于 `meddeep/data/regions.py`，与当前检索系统解耦，未自动下载或注入数据。接口准备程度及不能猜测的私有字段见 [数据准备报告](phase3b_data_readiness.md)。

## Phase 2 扩展

`configs/phase2.yaml → publisher metadata/PMCID → deterministic decontaminated selection → selected original JPEGs → frozen GPU features → audit + full-validation baseline → independent B/C residual projection training → validation checkpoint selection → final protocol lock → full Test comparison`。

Phase 1 的数据与缓存目录不变；正式训练数据在 `data/phase2`，冻结特征在 `indexes/phase2/frozen`，权重在 `checkpoints/phase2/{infonce,hard}`，真实日志与评价在 `outputs/phase2`。两个网络各用 `Linear(512,256) → GELU → Dropout(0.1) → Linear(256,512)` 的零末层残差结构，只在缓存向量上训练。

训练门禁检查 `data_audit.json` 和 `baseline_validation.json`，要求 manifest 与冻结模型签名一致。挖掘模块只接收 train 记录，遇到 validation/test 直接抛错。模型选择依据全库双向 Validation Recall@1，MRR 作平局次序。最终测试要求先存在锁定配置和 checkpoint SHA256 的协议。

检索服务增加可选 checkpoint，核验基础模型身份，投影原始特征后另存派生索引；查询文本也应用同一个文本头，图像查询直接读对应投影图像缓存。归一化文本与图像加权后可做联合查询。原始检索仍是默认，可随时回退。完整协议见 [phase2_protocol.md](phase2_protocol.md)。

以下为 Phase 1 原始链路说明。

当前链路：配置 → 官方 split 的流式图文 → PNG 与 JSONL manifest → 冻结 BiomedCLIP → 逐 ID 特征缓存 → 对齐特征包 → 精确内积索引 → 检索服务 → Streamlit。

文本与图像分别经过 PubMedBERT 和 ViT；OpenCLIP 内原有投影将两者输出到共同的 512 维空间。这些预训练投影不同于 Phase 2 将自主训练的残差投影头。本阶段不更新任何权重，使用 eval 和 inference_mode。

输入文本 token 形状 [B,256]，输入图像 [B,3,224,224]，输出两路 [B,512]。令 z=x/||x||₂，图文相似度 S=Z_text @ Z_image.T，形状 [N_text,N_image]。归一化内积等于余弦相似度。以图搜文对文本库求相似度，以图搜图对图像库求相似度并排除查询 ID。

NumPy 使用 float32 矩阵乘法和稳定降序排序。FAISS 如已安装可选择 IndexFlatIP；两种均为精确搜索，分数相同。同分使用 manifest 顺序打破平局。Phase 1 仅使用 NumPy 作为必须运行的兼容路径。

缓存签名包含样本 ID/图像 SHA256/图注/概念/来源划分，以及模型 revision、配置、预处理与依赖版本。逐样本 .npz 原子写入。最终 bundle 绑定完整 manifest 内容哈希和有序 ID；加载时重新验证对齐、有限值与单位范数。断点续跑不重新编码已验证通过的记录，损坏缓存会重新生成。

Phase 2 现已实现“冻结特征 → 残差投影 → 对称 InfoNCE”，仅在 Train 挖负例。后续 MMR 按 λ·相关性−(1−λ)·对已选集合的最大相似度贪心选取；集合网络计划使用置换不变池化并接收 query/candidate/selected。MMR 和集合网络尚未实现，概念覆盖弱监督也不等于医学证据完整性。
