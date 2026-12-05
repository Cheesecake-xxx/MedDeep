# Phase5：Soft Pink AI Studio 视觉升级

2026-12-05。只修改产品主题、前端组件与展示信息，未更换模型、算法、训练方案或数据。本轮没有安装任何依赖，没有删除已有模块。Phase4源码包与全部历史截图/结果保留，不覆盖旧交付。

## 集中设计系统

| 文件 | 职责 |
|---|---|
| configs/ui_theme.json | 颜色、字体、圆角、阴影、内容宽度与原导航值清单 |
| meddeep/ui_theme.py | 单一CSS入口、内联线性SVG图标、品牌/状态、白卡与模型卡组件 |
| .streamlit/config.toml | 原生Streamlit主题四个值的镜像，服务参数保持不变 |
| meddeep/product.py | 首页主卡、小入口及原有三个演示入口，沿用原go回调 |
| workbench.py | 七页视觉编排、原导航标签、结果卡、模型卡与系统信息展示 |
| meddeep/grounding_ui.py | 仅增加概念/响应分区标题，不改变任何模型调用或响应生成 |

配色采用奶油粉白#FFF7FA、白卡#FFFFFF、侧栏#FCEEF4、输入浅粉#FFF0F5、品牌#C85D8B、边框#F0DCE5、主文字#49313F。品牌色配白字对比度约3.89，不够小字号阅读，因此选中导航和主按钮使用深莓果#A94370，白字对比度约5.64；悬停#91345E。次级文字采用#786171，白底对比度约5.60，而非较浅的建议灰紫。清除Streamlit原生caption的0.6透明度，避免有效对比度再次降低。

状态区使用柔和绿/暖杏/低饱和红/蓝紫，均从同一配置读取。默认14px白卡圆角、轻微阴影；按钮/输入/标签采用较小一致圆角。字体优先Noto Sans SC，再使用Microsoft YaHei/PingFang/Segoe UI等本机字体，不访问字体CDN。

原生主题四个配置与JSON通过单元测试核对，修改主题时须同步这四个镜像值。科学数据表/矩阵的数值与渐变映射没有接入品牌调色；图像不使用滤镜、额外CSS透明度或混合模式。训练曲线数据与原有系列区分保留，只统一组件背景与外框。

## 七页改造

- 首页：MEDDEEP、医学多模态智能平台、英文Studio副标题与简洁介绍；两张主功能卡、四个小入口和原三个演示全部可用。
- 多模态检索：浅粉输入、玫瑰主按钮、白色结果卡；原排名/分数/图片/来源/查询方式/模型选择不变。
- 医学概念定位：清晰分隔“影像与医学概念”“区域响应对照”，原图、未监督、监督响应并列，人工框仍是原绿色；Token、透明度、框开关、矩阵和真实指标全部保留。
- 细粒度交互：Token选中状态与片段标签使用统一淡粉样式，Patch图只加展示外框，不重画其科学数据；coolwarm相似度矩阵与inferno热图原样保留。
- 检索对比：三列统一白卡，保留名次、原始分数、局部得分与变化，不校准或篡改结果。
- 模型中心：统一模型类型标签、名称、参数/状态卡，保留全部原始架构表、评价表和曲线，包括负结果。
- 系统信息：展示真实Python/PyTorch/CPU或CUDA环境、真实数据和模型来源；原数据访问说明仍全部保留。

原七个导航值依然为首页/统一检索/医学概念定位/细粒度交互/检索对比/模型中心/**数据准备**，`nav` key及go回调不变。最后一项仅format_func视觉显示为“系统信息”，没有新路由或URL。原首页演示按钮、各输入key与CPU/GPU选择逻辑保留。

侧栏使用项目自绘的Lucide风格统一圆角线性图标，不引入图标库；有品牌副标题MEDICAL AI STUDIO、工作空间/专业探索分组、玫瑰底白字选中、键盘focus边框、底部本地设备状态。没有依赖自动生成的st-emotion-cache类名。结构样式主要使用稳定data-testid、原生BaseWeb控件属性与项目可控的st-key-md_card_*。Streamlit升级后仍应重新运行浏览器验收。

## 真实截图

所有截图来自本机Chrome操作真实模型与数据，不是设计稿。完整七页保存在outputs/phase5/screenshots：

| 页面 | 实际截图 |
|---|---|
| 首页 | 01_home.png（本地运行产物，公开包未包含：../outputs/phase5/screenshots/01_home.png） |
| 多模态检索 | 02_search.png（本地运行产物，公开包未包含：../outputs/phase5/screenshots/02_search.png） |
| 医学概念定位 | 03_grounding.png（本地运行产物，公开包未包含：../outputs/phase5/screenshots/03_grounding.png） |
| 细粒度交互 | 04_interaction.png（本地运行产物，公开包未包含：../outputs/phase5/screenshots/04_interaction.png） |
| 检索对比 | 05_comparison.png（本地运行产物，公开包未包含：../outputs/phase5/screenshots/05_comparison.png） |
| 模型中心 | 06_models.png（本地运行产物，公开包未包含：../outputs/phase5/screenshots/06_models.png） |
| 系统信息 | 07_system.png（本地运行产物，公开包未包含：../outputs/phase5/screenshots/07_system.png） |

另保存科学矩阵、1280×800笔记本与390×844小屏截图。无ROCO影像或可按NIH公开条款展示的截图副本在docs/assets/pink；含ROCO影像的完整页面保留本地，不自动加入公开媒体。

![实际粉色首页](assets/pink/01_home.png)

![原色科学影像与响应](assets/pink/03_grounding.png)

## 实际验收与不变量

| 检查 | 结果 |
|---|---|
| 完整CPU单元 | 44通过，2项CUDA跳过 |
| 完整真实CPU集成 | 11通过，2项CUDA跳过 |
| GPU数学/真实推理/页面回归 | 19通过，无跳过 |
| 独立主题单元（已包含于总单元） | 2通过 |
| Chrome七页/控件/科学图像/响应式 | 通过，页面异常0 |
| 原模型/算法/划分/报告/旧CLI/依赖SHA | 159文件全部不变 |

测试报告位于outputs/phase5/{unit,integration,gpu,theme}.xml，浏览器报告browser_check.json，保护清单protected_before.json，最终regression_report.json。GPU实际使用既有RTX5060环境；CPU的CUDA跳过不是GPU通过证据。原检索顺序/分数、局部匹配、患者隔离、模型切换、原图映射和CPU/GPU一致性使用既有真实测试回归。

浏览器逐页核对选中导航背景rgb(169,67,112)/白色文字、caption透明度1；对实际科学图像检查filter=none、opacity=1、mixBlendMode=normal。1280笔记本主体无整体横向溢出，小屏原生侧栏可折叠、卡片换行；1440桌面保留三列对比。

实际检查修正过：通用容器选择器误包住布局根块，改为项目控制的卡片key；导航内嵌文字原生色覆盖，增加精确白字规则；caption原生半透明降低对比，改为不透明次级文字；长标题在笔记本小卡孤字换行，统一缩小入口图标和字号。科学矩阵截图曾遇Chrome GPU合成超时，验收浏览器改为软件合成并局部截矩阵，不修改产品计算或矩阵内容。

## 运行与回退

启动方式不变：start.cmd为CPU，start_gpu.cmd为CUDA，或start.ps1 -Port 8503。当前本机验收入口为http://127.0.0.1:8503。修改主题后需重启服务（原文件监听设置不变）并刷新页面。

复验命令：

```powershell
.\.venv\Scripts\python.exe -m pytest -m "not integration" -q
$env:MEDDEEP_INTEGRATION='1'
.\.venv\Scripts\python.exe -m pytest -m integration -q
.\.venv-gpu\Scripts\python.exe -m pytest tests/test_maxsim.py tests/test_grounding.py tests/test_workbench.py tests/test_grounding_integration.py -q
# 先启动本机8503
.\.venv\Scripts\python.exe -m scripts.check_pink_ui
.\.venv\Scripts\python.exe -m scripts.report_pink_ui
```

Phase4旧发布包及截图不覆盖，仍可用于历史版本参考。此次不重新制作/上传GitHub包，不改变模型和数据资源准备方式。没有新实验指标、临床能力或模型性能主张。
