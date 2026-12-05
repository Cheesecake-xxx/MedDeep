# MedDeep：基于视觉语言模型与细粒度跨模态对齐的医学多模态智能系统

当前首页采用**融合式医学主视觉**：透明手托发光人形叠在整页玫粉渐变上；说明按模块整合，输入框单独修正为浅粉底深色字。[查看当前实际界面与调整说明](docs/ui_cleanup.md)。以下独立图片框和Soft Pink截图作为历史版本保留。

**MedDeep: Medical Multimodal Intelligence System with Fine-grained Vision-Language Alignment**

界面现已升级为 **Soft Pink AI Studio**：樱花粉、奶油白与莓果玫瑰色。七个页面与CPU/GPU功能保持，模型/算法/数据/实验结果未修改，未新增依赖。统一主题与七页真实截图见 [Phase5视觉改造与回归报告](docs/phase5_ui.md)。

支持**中文 / English**界面：在侧栏顶部切换语言，七页导航、控件、提示和模型说明同步切换。语言选择仅影响显示，中文查询本地翻译并人工确认后送入模型；原始图注、Token、模型结果和CPU/GPU推理保持不变。见[中英界面说明](docs/ui_languages.md)。

**Bilingual UI:** choose 中文 or English at the top of the sidebar. All seven pages switch language; medical model queries remain in English.

七页提供 **? 上下文说明**：按模块保留标题旁入口，重要输入参数可悬停查看，详细说明统一收进侧栏“使用指南”；说明随中英切换同步变化。见[问号帮助使用说明](docs/context_help.md)。

一个可在本地 CPU / RTX 5060 上运行的医学多模态 AI 软件：文字与影像检索、Token-Patch 交互分析、八类医学概念区域响应。所有展示来自真实数据和模型，无需上传文件。本项目用于教学研究，不用于临床诊断。

核心开发已完成。Phase 4 只做产品与工程收尾，没有新增模型、训练或调参。原始 Frozen BiomedCLIP 是默认检索模型；负结果与失败案例完整保留。

![实际首页](docs/assets/pink/01_home.png)

## 两项主要功能，三个内置演示

| 功能入口 | 能做什么 |
|---|---|
| 多模态智能检索 | 文本搜图、图像搜文、图像搜图、图文联合查询；内置32对真实ROCO图文，查看原图/图注/来源 |
| 医学概念定位 | 选择内置NIH胸片和八类固定概念，对照人工框与训练前后区域响应；一键成功/失败/退化案例 |
| 专业探索 | Token、Patch网格、相似度矩阵、MaxSim、候选重排序与片段响应；允许修改英文文本 |
| 模型中心 | 原始模型与自主训练头、参数量、真实训练曲线和完整评价，包括未取得提升的实验 |

三个完整演示流程见 [演示手册](docs/demo_scenarios.md)。普通用户页面聚焦输入、图像和结果；模型参数、算法与评价放在折叠专业设置和模型中心。中文可通过本地OPUS-MT翻译后人工编辑确认；模型会出现医学术语误译，详见[本地翻译说明](docs/local_translation.md)。

![真实NIH成功案例界面](docs/assets/pink/03_grounding.png)

绿框是人工标注，不是模型预测框。案例图由 NIH Clinical Center 数据与本项目真实输出生成，感谢 NIH Clinical Center；[原始数据](https://nihcc.app.box.com/v/ChestXray-NIHCC)，[Wang等，CVPR 2017](https://arxiv.org/abs/1705.02315)。演示案例不代表总体性能。[失败案例](docs/assets/final_grounding_failure.png)与[退化案例](docs/assets/final_grounding_regressed.png)同样保留。

## Windows启动

当前已准备资源的机器：双击 `start.cmd`（CPU）或 `start_gpu.cmd`（CUDA）。也可在 PowerShell 使用：

```powershell
.\start.ps1
.\start.ps1 -Device cuda
# 换端口 / 只检查
.\start.ps1 -Port 8503
.\start.ps1 -Device cuda -CheckOnly
```

默认访问本机8501端口。脚本不下载或训练，不修改系统环境。CMD启动无需放宽PowerShell策略。新机器先按 [安装与资源准备](docs/setup.md)建立项目独立环境；公开源码包不包含数据、权重或特征缓存，首页可以打开，缺资源的功能页会说明准备步骤，绝不显示模拟检索结果。

CPU环境：Python3.11、torch2.8.0+cpu、torchvision0.23.0。GPU环境：torch2.9.1+cu128、torchvision0.24.1+cu128，实际测试 RTX5060 Laptop 8GB。完整直接依赖见 requirements.txt / requirements-gpu.txt，当前依赖闭包快照见 requirements-phase4-cpu-lock.txt / requirements-phase4-gpu-lock.txt。

## 架构与自主实现范围

```mermaid
flowchart TD
    UI[Streamlit 首页与内置演示] --> W[产品服务与版本化缓存]
    W --> G[Frozen BiomedCLIP 全局双塔]
    G --> V[512维归一化向量]
    V --> R[NumPy精确检索 · 默认]
    V --> P[Phase2独立残差头 · 可切换]
    G --> T[Token与196个Patch隐藏态]
    T --> L[Phase3A预训练投影外推 + MaxSim]
    R --> C[候选召回]
    C --> L
    L --> O[实验性局部重排序与响应]
    T --> H[Phase3B独立局部双MLP]
    B[NIH真实框并集软标签] -.已完成区域监督训练.-> H
    H --> A[八类概念条件空间响应]
    A --> X[原图 / 人工框 / 响应对比]
```

- **预训练能力**：官方 BiomedCLIP 提供 PubMedBERT、ViT-B/16 及预训练投影，本项目未从头训练基础模型。
- **自主实现**：残差头、对称 InfoNCE、train-only 困难负例筛选、双向 MaxSim、两阶段排序、坐标映射、空间监督训练与评价、缓存和完整软件。
- **自主训练**：Phase2 两套全局头与 Phase3B 局部双头，分别保存权重；不宣称发明 InfoNCE、MaxSim 或新的医学基础模型。
- 当前实际使用 **NumPy精确检索**。FAISS仅保留可选兼容接口，未作为最终验收后端，不宣称已完成FAISS部署。

详细数学和模块职责见 [架构说明](docs/architecture.md)、[代码目录](docs/repository_map.md)、[面试指南](docs/interview_guide.md)。

## 真实训练与数据协议

| 阶段 | 数据 | 可训练参数 | 实际训练 |
|---|---|---:|---|
| Frozen Global | 官方预训练权重，基础模型195,902,721参数 | 0 | 本项目不训练 |
| Phase2 InfoNCE | ROCO Train5,000 / Val1,000 / Test9,927 | 525,825 | GPU7轮，最佳2轮 |
| Phase2 Hard Negative | 同一固定划分，仅Train挖负例 | 525,825 | GPU7轮，最佳2轮 |
| Phase3A Local | Val1,000×1,000全候选库 | 0 | 未训练；Test未打开 |
| Phase3B Region | NIH880图 / 984框 / 726患者 | 462,592 | GPU11轮，最佳3轮 |

NIH区域图像原属官方分类test，**本项目重新建立自定义患者级定位划分，不是NIH原官方分类协议**：Train508患者/609图/680监督对，Val109/130/149，Test109/141/155。同患者、图像ID与跨split图像SHA无交叉；先Val选模，再最终Test，不拿训练图作最终评价。

数据获取、原始CSV与镜像逐项核验、模型revision和许可见 [来源](docs/sources.md)、[Phase3B报告](docs/phase3b_experiments.md)及 [第三方说明](THIRD_PARTY_NOTICES.md)。只下载所需数据；NIH区域影像约57.6MB，不下载全部112,120图。镜像JPEG不是原PNG无损副本。提示是八条类别文本，不是医生原始报告。

## 正式结果：保留提升与负结果

ROCO官方Test，9,927查询在完整9,927候选中排序；下面R@K为百分数。

| 模型 | 方向 | R@1 | R@5 | R@10 | MRR |
|---|---|---:|---:|---:|---:|
| Frozen BiomedCLIP | 文本→图像 | 30.18 | 57.38 | 68.84 | .4287 |
| InfoNCE全局头 | 文本→图像 | 28.97 | 56.12 | 67.35 | .4164 |
| Hard Negative全局头 | 文本→图像 | 29.21 | 56.11 | 67.43 | .4186 |
| Frozen BiomedCLIP | 图像→文本 | 29.02 | 56.77 | 68.59 | .4196 |
| InfoNCE全局头 | 图像→文本 | 27.47 | 54.36 | 66.21 | .4014 |
| Hard Negative全局头 | 图像→文本 | 27.93 | 54.90 | 66.76 | .4065 |

Phase2两套头均未超过Frozen。Phase3A Validation上的全库Local R@1为41.3%/34.3%，低于同候选库Global60.7%/57.2%；最佳非平凡融合60.0%/58.2%，配对Bootstrap未显示可靠双向增量，按门禁封存该阶段Test，没有反复调参制造提升。

NIH自定义独立Test：109患者、141图、155图像—概念对。

| 方法 | Pointing | 框内响应质量 | 最高40Patch区域覆盖 |
|---|---:|---:|---:|
| 未监督局部响应 | 2.58% | 4.59% | 10.87% |
| 区域监督局部头 | 54.19% | 33.67% | 82.72% |

中心点Pointing基线20%。没有预测边界框，因此不报告BBox IoU。框内质量与区域覆盖不是诊断准确率。结节25%、肺不张27.27%、气胸33.33%仍弱，心脏增大22例全中不代表临床100%。完整数值、各类结果和训练日志见 [公开证据](docs/evidence/experiment_summary.json)、[历史实验](docs/experiments.md)、[Phase3A](docs/phase3a_experiments.md)、[Phase3B](docs/phase3b_experiments.md)。本轮仅整理既有结果，没有新评价实验。

## 测试、交付和学习

最终测试与真实浏览器验收记录见 [最终交付报告](docs/final_report.md)。合成张量只验证数学与工程不变量；实际UI与推理使用真实数据和权重。CPU/GPU单独验收，旧全局排序、模型切换和历史权重保持不变。

```powershell
.\.venv\Scripts\python.exe -m pytest -m "not integration" -q
$env:MEDDEEP_INTEGRATION='1'
.\.venv\Scripts\python.exe -m pytest -m integration -q
```

[产品指南](docs/product_guide.md) · [三个演示](docs/demo_scenarios.md) · [16项面试指南](docs/interview_guide.md) · [最终报告](docs/final_report.md) · [历史进度](PROGRESS.md)

## 公开仓库与已知局限

公开包排除原始数据、所有权重、特征、虚拟环境、账户凭据、签名URL和大规模运行产物。数据/模型按来源自行获取，自主权重需由权利人授权提供；SHA清单在 [权重manifest](docs/evidence/weights_manifest.json)。全部正式资产和失败实验保留在本地，不因打包删除。

项目自主源码授权状态见 [LICENSE](LICENSE.md)，不擅自替权利人授予通用开源许可。第三方各自许可见 [NOTICE](THIRD_PARTY_NOTICES.md)。公开包是可展示源码，不包含可直接代替本地模型的模拟结果；当前源码仓库：[Cheesecake-xxx/MedDeep](https://github.com/Cheesecake-xxx/MedDeep)。

局限包括英文优先、ROCO预训练来源重叠未完全排除、仅8类固定医学概念、14×14分辨率、粗框和单来源小样本、概念特异性与解剖先验贡献尚未充分分离。不是开放词汇定位，也不是临床诊断系统。核心开发正式收尾，不自动开展下一轮训练。

## 原始论文与开源项目

[BiomedCLIP官方模型与引用](https://huggingface.co/microsoft/BiomedCLIP-PubMedBERT_256-vit_base_patch16_224) · [CLIP](https://arxiv.org/abs/2103.00020) · [Transformer](https://arxiv.org/abs/1706.03762) · [ViT](https://arxiv.org/abs/2010.11929) · [InfoNCE/CPC](https://arxiv.org/abs/1807.03748) · [ColBERT](https://arxiv.org/abs/2004.12832) · [NIH](https://arxiv.org/abs/1705.02315) · [ROCOv2](https://doi.org/10.1038/s41597-024-03496-6) · [OpenCLIP](https://github.com/mlfoundations/open_clip) · [timm](https://github.com/huggingface/pytorch-image-models) · [PyTorch](https://github.com/pytorch/pytorch) · [Streamlit](https://github.com/streamlit/streamlit)
