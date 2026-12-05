# MedDeep 最终交付报告

最终名称：**MedDeep：基于视觉语言模型与细粒度跨模态对齐的医学多模态智能系统**。

英文：**MedDeep: Medical Multimodal Intelligence System with Fine-grained Vision-Language Alignment**。

2026-12-05，Phase4最终交付。所有核心AI开发已完成，本轮未新增模型、训练、调参或指标优化。后续进入维护与课程演示，不自动启动新研究方向。

## 产品与架构

首页突出多模态检索与医学概念定位，提供三个完整内置演示。七个页面：首页、统一检索、医学概念定位、细粒度交互、检索对比、模型中心、数据准备。统一青蓝/深色文字/浅灰背景，输入与结果卡片保持间距，普通用户页隐藏专业参数。结果保留名次、图注、大图、原配对与来源，支持保存图像。加载/资源缺失/无标注/空结果状态有明确提示，无资源时不生成随机输出。

```mermaid
flowchart TD
 H[产品首页 · 三个真实演示] --> W[Workspace与资源缓存]
 W --> G[Frozen BiomedCLIP默认Global]
 G --> N[NumPy归一化精确检索]
 W --> P[Phase2可切换残差投影]
 G --> T[Token/Patch隐藏态]
 T --> L[Phase3A MaxSim与候选重排]
 T --> R[Phase3B独立局部双头]
 R --> S[八类概念空间响应 / 人工框对照]
 E[真实历史报告与训练曲线] --> M[模型中心与专业探索]
```

原始模型提供预训练表示能力；自主实现模块是投影、损失、困难负例筛选、MaxSim、重排、区域软监督、训练与软件工程。自主训练模块仅是两个Phase2头及一个Phase3B局部双头，不是新的基础模型。FAISS保留可选接口，最终实际后端是NumPy，不虚构FAISS运行。

## 实际数据与训练

| 阶段 | 数据 | 参数/训练情况 |
|---|---|---|
| Phase1 | 32对真实ROCO演示图文，与正式实验独立 | 冻结BiomedCLIP，195,902,721基础参数 |
| Phase2 B | Train5,000 / Val1,000 / Test9,927 | 525,825训练参数，GPU7轮，最佳2 |
| Phase2 C | 同一固定划分，困难负例仅Train | 525,825训练参数，GPU7轮，最佳2 |
| Phase3A | Val1,000×1,000 | 无新增训练，增量门禁失败，Test封存 |
| Phase3B | NIH880图/984框/726患者 | 462,592训练参数，GPU11轮，最佳3 |

NIH实际自定义患者Train/Val/Test为508/109/109，图像609/130/141，监督对680/149/155。全体来源原NIH官方分类test，因此不是原官方分类测试协议，不能与其论文结果公平比较。检查患者/图像/跨split图像SHA不交叉，先Val选模再最终Test；框与官方CSV逐项核验，官方与镜像CSV字节一致。只下载57.6MB框影像；JPEG有损镜像不冒称原PNG。

Phase3B双头为LayerNorm→768→256→128、GELU/Dropout/L2归一化；真实框并集面积与14×14 Patch重叠构造软标签，空间CE训练。冻结编码器的880图特征提取50.65秒，正式轻量训练调用12.75秒，计时范围不同。学习率、早停、best/last与RNG恢复均保留；Phase4没有重训。

## 真实结果与负结果

全ROCO Test9,927候选：Frozen双向R@1=30.18%/29.02%，MRR=.4287/.4196；InfoNCE=28.97%/27.47%、.4164/.4014；Hard=29.21%/27.93%、.4186/.4065。两套头未超过原模型，仍保留对比与权重，不选择性隐藏。

Phase3A Val Global双向R@1=.607/.572，Local=.413/.343，最佳非平凡融合=.600/.582；配对Bootstrap未证实可靠双向增量。没有打开该阶段Test，也没有把配对信号或可视化当成定位真值。

| NIH自定义Test155对 | Pointing | 框内响应质量 | 最高40格区域覆盖 |
|---|---:|---:|---:|
| 原局部响应 | 2.58% | 4.59% | 10.87% |
| 区域监督响应 | 54.19% | 33.67% | 82.72% |

中心点Pointing20%。小结节25%、肺不张27.27%、气胸33.33%仍弱；大框更容易命中。输出没有预测框，不报告BBox IoU，响应热图不等于像素级病变分割。全部主要指标与各类结果来自 [真实证据摘要](evidence/experiment_summary.json)，不是Phase4重新评价结果。

## 真实界面与演示

![首页](assets/final_home.png)

![真实成功案例](assets/final_grounding_success.png)

[失败案例](assets/final_grounding_failure.png)、[退化案例](assets/final_grounding_regressed.png)、[专业矩阵](assets/final_grounding_matrix.png)、[模型中心](assets/final_model_center.png)。这些是实际Chrome截图，NIH相关展示感谢NIH Clinical Center并引用原论文，绿色框来自人工标注。没有将ROCO影像截图混入公共媒体；本地完整检索截图另存在outputs/phase4。

三个场景的操作与案例ID见 [演示手册](demo_scenarios.md)，不是只挑好的病例。原五页与历史app/local_app入口仍保留且回归；推荐产品入口统一为workbench.py。

## 最终验收

| 检查 | 实际结果 |
|---|---|
| CPU单元（含发布与无资源状态） | 42通过，2项CUDA跳过 |
| CPU真实集成 | 11通过，2项CUDA跳过 |
| GPU数学/真实模型/页面回归 | 19通过，无跳过 |
| Chrome真实产品交互 | 14项通过，页面异常0 |
| 正式资产哈希 | 20项保持一致 |
| 导出源码独立目录单元测试 | 40通过，4跳过；无数据/权重/原审计张量 |

最终验收的机器可读来源：[final_checks.json](evidence/final_checks.json)。单元、真实集成与GPU报告分开，CPU因无CUDA跳过的项在GPU环境另行运行；合成测试不作为真实模型证明。最终真实Chrome覆盖四种全局查询、修改文本与否定词、Token/Patch、两阶段对比、成功/失败/退化、概念切换无标注提示、模型中心和返回首页，共14项，无页面异常。

依赖pip check两环境通过；Windows启动脚本CPU/CUDA CheckOnly通过，最终CPU浏览器服务使用start.ps1实际启动。新机器安装指令与官方wheel版本核对，但未在另一台全新Windows机器完整安装测试，不声称跨机器部署已验收。

核心旧权重、正式评价报告和基线缓存前后SHA保持一致。没有新训练记录或正式研究结果被改写。资源探针只运行一个已有全局查询和一个NIH响应，检查冻结编码器共享、缓存命中/不改写与内存复用，结果在本地outputs/phase4/resources_cpu.json和resources_cuda.json；不能当成统一性能benchmark。

该单次检查中，CPU进程RSS约1,964MiB；GPU进程RSS约2,602MiB，CUDA峰值allocated约791MiB、reserved874MiB。计入各自模型加载/缓存状态，不能将约7.52/10.17秒调用时间当作CPU/GPU速度对比；模型共享与缓存复用检查均通过。

## 公开交付与许可

公开发布采用允许清单：源码、配置、文档、紧凑真实摘要、已筛选截图。凭据/私钥/签名URL/个人账号路径扫描、8MiB文件限制及内部文档链接检查通过后才生成ZIP；不输出凭据原文。测试包含敏感样式的合成字符串，扫描首轮命中该测试常量后改为运行时构造，检测能力保留。

公共副本中指向未分发运行资产的旧文档链接转换为明确的“仅本地”说明，原文档/原始运行产物留在项目。data、checkpoints、indexes、outputs、环境、所有权重与ROCO图像媒体均不进入公共包。本地正式权重、训练日志、历史结果和失败记录没有删除。一次性探测脚本归档，两个有效历史入口保留；不对未知用户文件批量清理。

上述运行目录仅保留空的.gitkeep占位，不包含任何运行资产。初版独立导出验收发现outputs父目录缺失导致pytest临时目录创建失败，加入空目录占位后重打包复验；不是数据或模型替换。失败验收XML仍保留于本地。仅清理本轮可确认的pytest临时目录，含链接或未知内容的目录跳过。

生成的Git仓库只在本地初始化/stage，没有配置remote或推送GitHub。发布包位置与文件哈希清单在本地outputs/phase4/release_audit.json。源码自身授权状态见 [LICENSE](../LICENSE.md)：权利人尚未指定通用开源许可，本次不代其授权MIT。第三方模型MIT与数据许可各自独立，见 [NOTICE](../THIRD_PARTY_NOTICES.md)。

## 运行与交接

当前机器双击start.cmd/start_gpu.cmd，或PowerShell运行start.ps1；默认8501，验收服务8503。CPU与RTX5060独立环境，数据和缓存保持版本隔离。新环境、权重SHA与数据恢复按 [setup.md](setup.md)操作。没有自主模型公共下载地址时不伪造链接，不为首次启动自动训练。16项学习知识点及真实代码关联在 [面试指南](interview_guide.md)。

仍未解决的能力限制：英文优先、预训练来源重叠不完全可排除、全局头未超Frozen、无可靠MaxSim检索增量、区域仅八类固定提示、粗标注与低分辨率、小样本单来源、未充分分离解剖先验与概念特异性、没有外部临床验证。MS-CXR/CheXlocalize完整授权文件仍不属于交付。项目核心开发到此结束，后续仅维护与展示。
