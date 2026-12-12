# MedDeep：基于视觉语言模型与细粒度跨模态对齐的医学多模态智能系统

**MedDeep: Medical Multimodal Intelligence System with Fine-grained Vision-Language Alignment**

本地医学图文检索与概念响应探索工作台，面向课程学习和 AI 技术展示。支持 CPU / NVIDIA CUDA、中文/英文界面及离线模型推理；仅供研究与教学，不用于临床诊断。

![实际运行的首页](docs/assets/pink/16_final_home.png)

## 主要功能与特色

- **真实多模态检索**：切换32、1000或5000对真实ROCOv2图文；文字搜图、图像搜文、图像搜图及图文联合检索。数据来源与原始图注可查；影像类型由图注保守推断，并非人工标注。
- **ROI局部检索**：选择内置影像与原图坐标，预览裁剪；BiomedCLIP重新编码局部区域，与全图检索的相关影像/图注并列比较。ROI尚无独立相关性真值。
- **细粒度交互**：Token-Patch相似度、MaxSim和局部响应；标准及扩展库先全局召回，再对候选按需计算局部特征并重排。局部及融合排序仍属实验功能。
- **八类概念区域响应**：真实NIH人工框、未监督/监督响应对照；多概念差异与只用Train框生成的空间先验用于模型行为探索，未标注不代表阴性。
- **14类中英文概念**：前八类支持区域监督响应，另六类仅供全局检索。固定中文概念使用本地词典；复杂中文由本地OPUS-MT翻译，须核对和确认英文。已有真实误译，详见[质量报告](docs/medical_translation_quality_20261206.md)。

BiomedCLIP是第三方预训练模型。Phase2的残差头、InfoNCE及困难负例和Phase3B局部头由本项目实现与训练；MaxSim、ROI及先验对照是已有思想在系统中的适配，不宣称提出全新基础模型或证明医学推理。详见[贡献边界](docs/contributions.md)和[课程论文材料](docs/course_paper_materials.md)。

## 真实评价与限制

- ROCOv2正式Test共9927候选，Frozen文本→图像R@1为30.1803%、MRR为0.428685；两套Phase2全局投影均未超过Frozen，完整双向结果见[历史实验](docs/experiments.md)。
- NIH自定义患者级独立测试包含155图像-概念对，Pointing从未监督2.58%到区域监督54.19%；该划分与NIH官方分类test协议不同，不能当作临床诊断率或跨论文公平比较。
- 局部交互未证明可靠全局检索增益。ROI未有相关性标注，真实局部示例见[产品验收](docs/product_enhancement.md)。中英文翻译未经过独立医学人员全面审核。

详细方法、数据、安装与来源：[系统架构](docs/architecture.md) · [产品功能与资源准备](docs/product_enhancement.md) · [操作指南](docs/product_guide.md) · [原始数据及模型许可](THIRD_PARTY_NOTICES.md)。项目权利人尚未授予通用源码开源许可证，详见[授权状态](LICENSE.md)。

## 首次运行：最小可用演示

先按 [安装步骤](docs/setup.md#新机器cpu环境)创建独立环境并安装 CPU 依赖，然后在仓库根目录运行：

```powershell
.\.venv\Scripts\python.exe -m scripts.download_model
.\.venv\Scripts\python.exe -m scripts.prepare_data --method viewer
.\.venv\Scripts\python.exe -m scripts.build_index
.\start.cmd
```

打开 <http://127.0.0.1:8501>，选择“快速演示 · 32”和“统一检索”，使用英文图注或内置影像执行查询。模型下载约 748 MiB，需要网络与磁盘空间；构建索引完成后的基础查询可离线运行。

| 功能 | 新机器所需资源 |
|---|---|
| 首页、说明与资源状态 | 安装 Python 依赖即可 |
| 32 对基础图文检索、ROI | 上述基础模型、32 对真实数据和特征索引 |
| 1000 / 5000 对图库 | 按 [资源说明](docs/product_enhancement.md)另行准备相应图库 |
| 八类监督区域响应 | 原 Phase3B 权重、对应 NIH 数据与冻结划分；公开仓库未附完整资源 |
| 复杂中文本地翻译 | 另行下载 OPUS-MT；固定概念词典不依赖翻译模型 |

缺少监督权重时，相关页面显示资源准备提示；仓库中的历史截图和实验摘要不能替代当前模型推理。基础检索可独立准备，无需先训练所有分支。

课程评阅、论文证据和截图说明见 [课程项目交付说明](docs/course_submission.md)。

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

项目自主源码授权状态见 [LICENSE](LICENSE.md)。公开可访问不等于已采用开源许可，第三方各自许可见 [NOTICE](THIRD_PARTY_NOTICES.md)。公开包是可展示源码，不包含可直接代替本地模型的模拟结果；当前源码仓库：[Cheesecake-xxx/MedDeep](https://github.com/Cheesecake-xxx/MedDeep)。

局限包括英文优先、ROCO预训练来源重叠未完全排除、仅8类固定医学概念、14×14分辨率、粗框和单来源小样本、概念特异性与解剖先验贡献尚未充分分离。不是开放词汇定位，也不是临床诊断系统。核心开发正式收尾，不自动开展下一轮训练。

## 原始论文与开源项目

[BiomedCLIP官方模型与引用](https://huggingface.co/microsoft/BiomedCLIP-PubMedBERT_256-vit_base_patch16_224) · [CLIP](https://arxiv.org/abs/2103.00020) · [Transformer](https://arxiv.org/abs/1706.03762) · [ViT](https://arxiv.org/abs/2010.11929) · [InfoNCE/CPC](https://arxiv.org/abs/1807.03748) · [ColBERT](https://arxiv.org/abs/2004.12832) · [NIH](https://arxiv.org/abs/1705.02315) · [ROCOv2](https://doi.org/10.1038/s41597-024-03496-6) · [OpenCLIP](https://github.com/mlfoundations/open_clip) · [timm](https://github.com/huggingface/pytorch-image-models) · [PyTorch](https://github.com/pytorch/pytorch) · [Streamlit](https://github.com/streamlit/streamlit)
