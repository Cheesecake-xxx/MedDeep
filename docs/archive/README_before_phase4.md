# MedDeep 医学多模态智能检索

MedDeep: Fine-grained Medical Vision-Language Retrieval and Grounding System.

## Phase 3B 区域监督模块（2026-12-05）

已在真实NIH边界框子集完成独立局部头训练与患者级测试，并接入“医学概念定位”页。880张JPEG镜像、984框、726患者；自定义Train/Validation/Test为609/130/141张，508/109/109患者。**这些影像原属NIH官方分类test，当前是自定义定位协议，不能与官方分类测试论文公平对比。**

冻结BiomedCLIP，训练独立Text/Patch `LayerNorm → 768→256→128`双头，462,592参数；RTX5060运行11轮，验证空间CE选第3轮。独立Test155个图像—概念样本的Pointing由2.58%升至54.19%，框内响应质量由4.59%升至33.67%，最高40个Patch的区域覆盖由10.87%升至82.72%；固定中心点基线20%。小结节/肺不张/气胸效果仍较弱，不能称为可靠通用定位。

支持八类固定英文概念提示，不是医生报告、任意短语或开放词汇定位；输出热图而非预测框，未计算BBox IoU。原始Global仍为默认，Phase2/3A不重新调优。启动命令不变，在侧栏选择“医学概念定位”。完整流程、逐类结果与真实案例见 [Phase3B实验](../phase3b_experiments.md)。

数据由NIH Clinical Center提供；[官方来源](https://nihcc.app.box.com/v/ChestXray-NIHCC)，[Wang等CVPR2017原论文](https://arxiv.org/abs/1705.02315)，[固定镜像revision](https://huggingface.co/datasets/timm/nih-chest-xray-14/tree/c1bf579641b3256b4d49924436984b82bee5834d)。官方FAQ允许使用并要求来源、致谢及引用，本项目遵守；原始CSV与镜像CSV哈希一致。仅下载57.6MB区域影像，没有下载整库。

## Phase 3A.5 统一工作台（2026-12-05）

新增入口 `workbench.py`：统一检索、细粒度交互、检索对比、模型中心、数据准备。默认 Frozen Global；Local MaxSim 与融合始终标为实验性。内置32对真实图文，四种全局查询、双向局部/融合、Token 点击、片段响应、14×14 网格、矩阵和真实来源可交互查看。正式实验与演示库分离；没有新增训练或使用 Phase 3A Test。

CPU/GPU 真实路径均已运行，旧全局缓存及全部 Phase 2 checkpoint 哈希不变。旧 `app.py`、`local_app.py` 继续保留。操作、截图和验收见 [产品指南](../product_guide.md)，数据授权与接口限制见 [Phase 3B 数据准备](../phase3b_data_readiness.md)。

```powershell
# CPU；也可运行 ./start.ps1
.\.venv\Scripts\python.exe -m streamlit run workbench.py
# RTX 5060：页面左侧选择 cuda
.\.venv-gpu\Scripts\python.exe -m streamlit run workbench.py
```

## Phase 3A 当前结论

已完成双向 Token-Patch MaxSim、原始768维诊断、全局候选+局部重排、局部特征缓存及响应工作台。Validation 1,000×1,000 双向评价和15种K/alpha配置没有显示可靠增量，**按停止规则不评价 Phase 3A Test、不开始局部训练**，继续默认原始全局模型。不要将响应图称为病灶定位。

- [完整实验与数学说明](../phase3a_experiments.md)
- 全部36行比较（本地运行产物，公开包未包含：outputs/phase3a/comparison.md），置信区间和名次保存在同目录 validation_results.json。
- 历史独立响应界面：`.\.venv\Scripts\python.exe -m streamlit run local_app.py --server.port 8502`。历史主界面仍可从 app.py 启动；现在推荐上方统一工作台，历史权重和全局索引不变。
- 复现：使用 GPU 环境运行 `python -m scripts.evaluate_maxsim`，随后 `python -m scripts.export_local_responses`；CPU环境运行 `python -m scripts.report_maxsim`。只读取Validation，禁止直接改配置为Test来绕过门禁。

这是本科《医学人工智能导论》课程的本地研究原型。Phase 1 的冻结 BiomedCLIP、32 对真实演示图文和中文 Streamlit 保留；Phase 2 增加正式数据审计、独立双残差投影、对称 InfoNCE、困难负样本、全库评价和原始/训练模型对比。实际训练结果以 [PROGRESS.md](../../PROGRESS.md) 和 [实验记录](../experiments.md) 为准。集合感知排序仍是后续研究目标。

## 直接启动（当前机器已配置项目环境时）

在项目根目录 PowerShell 运行：

```powershell
.\.venv\Scripts\python.exe -m streamlit run workbench.py
```

或运行 `./start.ps1`。浏览器打开 http://127.0.0.1:8501 。服务绑定本机回环地址。无需上传文件，内置图像来自提前下载的真实图文样本。第一次文字查询会载入约 748 MiB 模型权重，耗时包含模型加载；后续查询复用内存模型。以图搜文和以图搜图直接复用图像特征，不需要重新编码。

## 新环境安装

使用 Python 3.11 建立独立环境（本项目实际采用 3.11.15）：

实际完整依赖快照保存于 `requirements-lock.txt`；其中 PyTorch 的 `+cpu` wheel 需要配合下方官方 CPU 索引安装。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install torch==2.8.0 torchvision==0.23.0 --index-url https://download.pytorch.org/whl/cpu
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m scripts.doctor
```

CPU 即可运行全部基础功能。本轮安装的是 CPU PyTorch，所以 `cuda_available=false` 不表示显卡损坏。以后需要 GPU 时，在独立环境按 [PyTorch 官方安装说明](https://pytorch.org/get-started/locally/)选取支持 RTX 5060 架构的匹配 torch/torchvision wheel；不要只根据 nvidia-smi 的 CUDA 版本判断运行时兼容性。代码 `device: auto` 在 CUDA 可用时选 GPU。本轮尚未验证 CUDA 推理。

## 从真实来源重建闭环

```powershell
.\.venv\Scripts\python.exe -m scripts.download_model
.\.venv\Scripts\python.exe -m scripts.prepare_data
.\.venv\Scripts\python.exe -m scripts.build_index
.\.venv\Scripts\python.exe -m scripts.smoke
.\.venv\Scripts\python.exe -m scripts.audit_data
```

默认读取固定 revision 的官方 train 前 32 对。数据仅顺序抽取，不能视作有代表性的随机评估集；不下载约 18.6 GB 全量数据。配置位于 `configs/smoke.yaml`，可调整 count、split、batch_size、device、cpu_threads 与数据目录。各 CLI 支持 `--config`，下载支持 `--count/--split`，索引构建支持 `--split`；当前 UI 固定使用默认 smoke 配置。

默认使用 `datasets.load_dataset(..., streaming=True)`。若所在网络无法提供 parquet HTTP Range，可显式使用同一 HF 仓库的 Dataset Viewer 逐行传输：

```powershell
.\.venv\Scripts\python.exe -m scripts.prepare_data --method viewer
```

备用方式也只下载真实图像，核验 URL 内 revision，并在 manifest 标注 download_method，不替换数据或算法。模型下载支持 `.part` 断点续传、连接重试及官方 LFS SHA256 核验。所有缓存保存在项目目录，网络受限的 Codex 沙箱可能需要为下载命令开启网络权限；运行本地已构建的检索库无需网络。

再次执行 build_index 会检查逐样本缓存，复用已完成的编码；更改图注或模型版本会重新编码受影响样本，图像哈希损坏则拒绝继续。不同 split 的 manifest 和索引隔离保存。原始特征在 `indexes/base/<split>/`，后续训练特征应存新目录，不能覆盖原始基线。将来扩大数据规模时验证集与测试集必须从官方独立 split 抽取，不能从当前 train 演示库切分。

## 基础功能

- 以文搜图：英文医学文字 → BiomedCLIP 文本特征 → 图像库。
- 以图搜文：内置图像 → 缓存图像特征 → 原始英文图注库。
- 以图搜图：内置图像 → 图像库，默认排除查询图片自身。
- 中英文对照按钮填入已写明的英文示例；中文自由文本会给出明确提示，尚不声称具备中文检索能力。
- 结果展示真实图像、图注、CUI、余弦分数、ID、官方 split、已知数据来源与许可。
- NumPy 精确余弦检索为默认，不依赖 FAISS 的 Windows 兼容性。若另外安装 FAISS，可将 backend 改为 faiss，使用 IndexFlatIP；未安装时回落 NumPy。本轮不声称已验证 FAISS 运行。

Phase 2 已增加可选训练模型切换、同一查询对比和归一化图文加权融合。训练模型只有通过验证并注册后才显示，不生成模拟训练曲线。以文搜文、PCA/UMAP、MMR 与集合感知排序留待后续。

## Phase 2 正式训练与复现

本机 CPU 环境 `.venv` 与独立 GPU 环境 `.venv-gpu` 分开。后者复用已验证的 CUDA torch/torchvision，只在新环境安装 `requirements-gpu.txt` 中的依赖，不更改原 conda 环境。新机器应先准备支持本机 GPU 的 PyTorch；从该 CUDA 环境的 Python 创建 `--system-site-packages` venv，或在完全独立 venv 中先安装匹配的官方 CUDA torch/torchvision，再安装其余依赖。完整实际版本快照在 `requirements-gpu-lock.txt`。

```powershell
# 固定版本元数据、PMCID 去污染、随机 5000/1000、完整 Test 9927
.\.venv\Scripts\python.exe -m scripts.prepare_benchmark
# 正式基准特征独立于 Phase 1；可断点续跑
.\.venv-gpu\Scripts\python.exe -m scripts.build_benchmark_features
# 先审计；近重复候选未处理时明确失败，不允许训练
.\.venv-gpu\Scripts\python.exe -m scripts.audit_benchmark
# 仅在首次训练前，按固定规则替换近重复 Train/Validation，Test 不变
# 若审计发现候选：运行 refine_benchmark，再重建特征并重复审计，直到通过
.\.venv\Scripts\python.exe -m scripts.refine_benchmark
.\.venv-gpu\Scripts\python.exe -m scripts.build_benchmark_features --splits train validation
.\.venv-gpu\Scripts\python.exe -m scripts.validate_benchmark
# B / C 均从近恒等初始头独立训练，禁止覆盖已有实验；续训使用 --resume
.\.venv-gpu\Scripts\python.exe -m scripts.train_projection --variant infonce
.\.venv-gpu\Scripts\python.exe -m scripts.train_projection --variant hard
.\.venv-gpu\Scripts\python.exe -m scripts.evaluate_projection --variant infonce
.\.venv-gpu\Scripts\python.exe -m scripts.evaluate_projection --variant hard
# 先锁定全部超参与 checkpoint，再执行 Test
.\.venv-gpu\Scripts\python.exe -m scripts.evaluate_projection --freeze-protocol
.\.venv-gpu\Scripts\python.exe -m scripts.evaluate_projection --split test --variant frozen
.\.venv-gpu\Scripts\python.exe -m scripts.evaluate_projection --split test --variant infonce
.\.venv-gpu\Scripts\python.exe -m scripts.evaluate_projection --split test --variant hard
.\.venv\Scripts\python.exe -m scripts.phase2_results
# 真实 CPU / CUDA 检索验收（3 种模式 + 联合查询）
.\.venv\Scripts\python.exe -m scripts.check_trained_retrieval
.\.venv-gpu\Scripts\python.exe -m scripts.check_trained_retrieval --config configs/phase2.yaml --split validation --device cuda
```

这些命令用于复现整个流程；当前目录的已有正式实验请直接查看，不要从头覆盖。`refine_benchmark` 仅允许在训练前执行，保留旧清单、排除规则和替换 seed。训练恢复会严格校验数据与超参；新的超参实验需使用新目录和新配置。最终协议一旦锁定，不允许替换模型后复用 Test 评价。

正式数据位于 `data/phase2`，冻结特征在 `indexes/phase2/frozen`，训练权重在 `checkpoints/phase2`，真实日志、曲线、全量查询名次和失败候选在 `outputs/phase2`。逐图来源来自同一数据集发布者的固定版本原始 JPEG，避免为随机样本遍历 18GB 图像。HF 与原始逐图源存在少量像素差异，已保留来源核验；三种模型始终使用相同的正式候选库。

工作台的交互候选库仍是独立的 32 对演示图文，便于快速 CPU 运行；正式 Validation 与 Test 是完整的 1,000 / 9,927 候选库，不能把界面小库分数当成正式评估。[正式协议](../phase2_protocol.md)说明随机抽样、数据清洗、负例规则、数学目标与局限性。

## 测试

```powershell
.\.venv\Scripts\python.exe -m pytest -m "not integration" -q
$env:MEDDEEP_INTEGRATION='1'
.\.venv\Scripts\python.exe -m pytest -m integration -q
```

单元测试中的合成向量只检查数学、哈希与缓存行为，不证明模型检索效果。integration 使用已经下载的真实数据/权重，通过 Streamlit AppTest 实际点击三个检索模式，并阻止 Requests 网络调用检查本地运行。`scripts.smoke` 另外记录真实配对指标与三种搜索案例。

## 结果与边界

真实运行记录见 [PROGRESS.md](../../PROGRESS.md) 和 [实验记录](../experiments.md)，机器可读结果保存在 `outputs/`。smoke 指标只衡量当前 32 对原始配对排名，不能当成独立测试精度或临床相关性。没有训练结果时，不生成训练曲线和训练后对比。

HF 四个字段没有逐图 PMC ID、论文链接或原文许可，因此 Phase 1 旧演示 manifest 中这些值明确为 null。Phase 2 已从发布者 `license_information.csv` 补齐正式数据的 PMCID、原文链接与署名许可，并进行论文重叠审计。数据集链接不会冒充原文链接。HF 镜像标注 CC-BY-NC-SA-4.0，Zenodo 标注 CC-BY-NC-4.0，差异已记录。[来源核实](../sources.md)给出地址、版本与限制。

BiomedCLIP 基于 PMC-15M 预训练，ROCOv2 同样来自 PMC，可能有重叠。无法声称这是严格未见泛化评估。权重仓库标注 MIT，模型卡限定研究和复现用途，本项目只交付本地课程研究原型。所有分数都是检索相似度，不是疾病诊断置信度；不作为临床诊断系统。

## 工程入口

- `meddeep/data/roco.py`：真实数据读取、manifest 与来源记录。
- `meddeep/models/biomedclip.py`：官方本地加载方式、离线双塔与 L2 归一化。
- `meddeep/features.py`：内容签名、特征缓存、增量编码与对齐检查。
- `meddeep/retrieval/`：精确索引和检索服务。
- `meddeep/evaluation/`：双向配对 Recall@1/5/10 与 MRR。
- `scripts/`：环境、下载、编码、smoke 和审计命令。
- `app.py`：中文交互界面。
- [完整开发计划](../../PROJECT_PLAN.md)、[架构原理](../architecture.md)、[中文学习笔记](../learning_notes.md)、长期约束（本地运行产物，公开包未包含：AGENTS.md）。
