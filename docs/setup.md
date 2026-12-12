# Windows安装、资源准备与启动

推荐Python3.11。当前验证机器采用3.11.15；CPU PyTorch2.8.0+cpu/torchvision0.23.0，RTX5060 Laptop 8GB采用2.9.1+cu128/0.24.1+cu128。两环境分开，以下命令不修改系统Python或原Conda环境。

## 已准备资源的当前机器

双击 `start.cmd` 运行CPU，双击 `start_gpu.cmd` 运行GPU。CMD直接调用项目Python，不需要更改PowerShell执行策略。浏览器访问本机8501端口。PowerShell可使用：

```powershell
.\start.ps1
.\start.ps1 -Device cuda
.\start.ps1 -Port 8503
.\start.ps1 -Device cuda -CheckOnly
```

脚本先只读检查依赖/CUDA和资源状态，不下载、不训练。端口被占用时换Port，不自动终止其他程序。关闭服务在启动终端按Ctrl+C。文件监听关闭，改代码后重启。推理设备可在侧栏“运行设置”切换；CPU模式不要求FAISS或CUDA。

## 新机器CPU环境

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install torch==2.8.0 torchvision==0.23.0 --index-url https://download.pytorch.org/whl/cpu
.\.venv\Scripts\python.exe -m pip install --no-compile -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

`requirements-phase4-cpu-lock.txt`是当前直接依赖的已安装递归闭包快照，重建精确环境时先装上方CPU wheel，再安装该lock。主requirements是简化维护列表。浏览器测试另装 `requirements-ui-test.txt`，脚本复用本机Chrome，不自动下载浏览器。历史lock保留但不作为新用户首选。

安装较慢时可使用上面的 `--no-compile` 跳过安装阶段的字节码预编译，不改变运行时计算。若没有推荐的 Python 3.11，请安装匹配版本后按步骤创建环境，避免覆盖系统或其他项目环境。网页出现资源提示时，先完成基础模型、数据和索引三个步骤；不要把资源缺失当作模型结果。

## RTX5060独立CUDA环境

```powershell
py -3.11 -m venv .venv-gpu
.\.venv-gpu\Scripts\python.exe -m pip install torch==2.9.1 torchvision==0.24.1 --index-url https://download.pytorch.org/whl/cu128
.\.venv-gpu\Scripts\python.exe -m pip install -r requirements-gpu.txt
.\.venv-gpu\Scripts\python.exe -m pip check
.\start.ps1 -Device cuda -CheckOnly
```

命令与[PyTorch官方对应版本安装页](https://pytorch.org/get-started/previous-versions/)核对。`requirements-phase4-gpu-lock.txt`记录实际依赖闭包。本项目当前GPU环境复用既有CUDA运行时创建，已实际运行；新机器仍需兼容驱动，不能只根据nvidia-smi显示的CUDA版本判断PyTorch是否支持显卡。当前pip check两环境均通过；未在另一台全新Windows机器完整安装验证，不作已跨机器验收的声明。

## 从公开源准备基础检索

公开源码包不含数据/权重/缓存；首页可打开，资源不全的功能页会说明准备方法。首次构建会联网；构建完成后的查询离线运行。

```powershell
.\.venv\Scripts\python.exe -m scripts.download_model
.\.venv\Scripts\python.exe -m scripts.prepare_data
.\.venv\Scripts\python.exe -m scripts.build_index
```

下载脚本固定BiomedCLIP revision `9f341de24bfb00180f1b847274256e9b65a3a32e`及本地tokenizer配置，核验官方LFS/文件SHA并支持断点续传，不额外下载BERT主体。默认32对真实ROCOv2作为产品演示库，不作为独立泛化结果。若streaming传输不支持Range，可用同来源公开viewer：

```powershell
.\.venv\Scripts\python.exe -m scripts.prepare_data --method viewer
```

原全局缓存目录是indexes/base/train；不同runtime需要时写独立workbench缓存，不覆盖CPU基线。数据和模型的具体条款见 [第三方说明](../THIRD_PARTY_NOTICES.md)。没有完整资源时不使用随机结果替代。

## 自主训练权重与区域资源

本阶段不启动新训练。当前交付机器已保留所有正式权重，公开源码ZIP默认不附带。若从备份迁移，先按来源条款合法准备资源，再将已有文件复制到以下相对位置：

| 文件/目录 | 作用 |
|---|---|
| checkpoints/phase2/infonce/best.pt | 原InfoNCE全局头 |
| checkpoints/phase2/hard/best.pt | 原困难负样本全局头 |
| checkpoints/phase3b/alignment/best.pt | 已训练八类区域模型 |
| data/phase3b/metadata、records.json、splits.json、images | NIH真实数据与原冻结患者清单 |
| outputs/phase2、outputs/phase3a、outputs/phase3b | 历史原始报告，模型中心按实际文件读取 |

权重SHA见 [manifest](evidence/weights_manifest.json)。恢复后核验SHA，不把不同数据/基础权重对应的checkpoint混用。区域页面同时检查基础权重身份、样本digest、概念配置和checkpoint版本；缺少真实原始文件时展示准备提示，不把公开摘要当作实时推理。

NIH影像可按既有脚本选择下载原CSV的880个ID，但应保留/恢复原 `splits.json`，不要为演示重划患者。合法获取指令与官方公开下载方式见 [Phase3B报告](phase3b_experiments.md)。未提供自主权重的公共下载地址；不会伪造模型链接，也不在Phase4自动重训替代。未经许可的MS-CXR/CheXlocalize数据不属于交付资产。

## 验收命令

```powershell
.\.venv\Scripts\python.exe -m pytest -m "not integration" -q
$env:MEDDEEP_INTEGRATION='1'
.\.venv\Scripts\python.exe -m pytest -m integration -q
.\.venv-gpu\Scripts\python.exe -m pytest tests/test_maxsim.py tests/test_grounding.py tests/test_workbench.py tests/test_grounding_integration.py -q
# 先另开终端 start.ps1 -Port 8503
.\.venv\Scripts\python.exe -m scripts.check_final_browser
```

数学测试可用显式合成张量；带integration标记的验收使用真实权重与真实本地数据。CPU环境跳过CUDA项是预期行为，不能拿跳过项声称GPU已运行；GPU报告另行保存。环境/资源报错时参照本页检查，不更换模型、不下载整库、不删除历史结果。
