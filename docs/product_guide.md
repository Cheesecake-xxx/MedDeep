# MedDeep 统一工作台操作与验收

## 三库、ROI与概念对照

在侧栏“检索库”选32/1000/5000，类型筛选基于图注文字推断，界面显示当前实际数量。统一检索保持四种原任务；“双语医学概念库”可选14类并填入英文提示。八类概念有区域监督，其余六类仅全局搜索；中文复杂查询须校对译文。

展开“局部区域检索 ROI”，选内置图像并调整水平/垂直原图像素范围，查看预览后点击检索；全图与裁剪的相关图像、图注分别并排显示。定位页可展开多概念对比，启用后选择2–4类与差异图A/B，绿色框为真实人工标注，训练先验只由Train框统计。未标注不代表不存在；可使用验证集多概念预设。功能及限制见[产品验收](product_enhancement.md)。

以下为历史界面操作记录。

当前帮助入口按模块整合：只在模块标题旁放一个小问号；按钮使用悬停说明，重要参数保留原生help，其余解释请展开侧栏“使用指南”。医学文本搜索框单独改为浅粉背景配深色字；整体玫红风格保留。首页使用透明手/发光人形叠在整页渐变上，实际效果见[当前界面](ui_cleanup.md)。以下历史操作记录保留。

每个主要模块、输入选择框、参数控件、图片和表格都配有 **?** 说明。悬停查看；模块旁的粉色问号也可点击展开并保持显示，用Tab和Enter也能打开。第一次使用不必先读懂所有术语，遇到不清楚的地方就查看问号。详细示例见[上下文帮助](context_help.md)。

侧栏顶部 **Language / 语言** 可选择中文或English，七页同步切换。此设置仅控制界面文案；医学查询仍需英文，原始图注、Token及模型结果不翻译。详情见[中英界面说明](ui_languages.md)。

## 当前视觉：Soft Pink AI Studio

Phase5仅升级七页外观：奶油粉白背景、莓果玫瑰交互、统一线性图标/白卡/模型卡、分组导航和设备状态。首页两个主功能与四个小入口保留全部旧演示；“系统信息”显示名仍对应原“数据准备”导航值。输入、查询、模型、热图、人工框和CPU/GPU逻辑不变，无新增依赖。

说明文字使用足够对比的深灰紫与不透明文本，白字交互使用更深玫瑰色；医学影像/热图/科学矩阵不染粉、不改科学色阶。启动方式不变，重启并刷新后生效。七页实际截图与回归报告见 [Phase5 UI说明](phase5_ui.md)，以下Phase4及早期数字/截图作为历史记录保留。

## 最终产品：从首页开始

最终名称为“MedDeep：基于视觉语言模型与细粒度跨模态对齐的医学多模态智能系统”。双击start.cmd（CPU）或start_gpu.cmd（CUDA），也可运行start.ps1；首页不提前载入大模型，优先进入多模态检索或医学概念定位。当前七页，原有六页全部保留并新增首页。

首页三项一键演示对应 [完整流程](demo_scenarios.md)。检索默认Frozen Global，四种查询保持原路径，模型/alpha/候选数放入专业设置；结果两列显示，详情展开大图、原始配对、来源与图像保存。细粒度页仍可修改英文文本和选择Token，跳转两阶段对比。

定位页“内置演示”可一键切换真实成功/失败/退化案例，默认使用独立Test；允许查看全部内置影像与八类概念。没有标注的概念不判断阴性，人工框开关和透明度为主要控件；Token、矩阵和总体指标在专业折叠区/模型中心。所有图片来自真实输出。

当前机器最终验收：42单元通过/2CUDA跳过，11真实集成通过/2CUDA跳过，19GPU相关通过，Chrome14项交互通过。新环境/资源恢复见 [setup](setup.md)，最终实拍首页/定位/模型中心见 [交付报告](final_report.md)。以下是历史阶段的操作和验收记录。

## Phase3B 新增第六页：医学概念定位

2026-12-05：真实NIH区域监督模型已训练和独立患者测试，启动命令保持不变。在侧栏选择“医学概念定位”，默认浏览自定义Test案例；选择内置胸片、支持的八类概念，可并排查看原图、Phase3A响应、Phase3B监督响应。支持人工框开关、Token切换、匹配矩阵和透明度。类别提示不是医生报告；不能输入任意自由短语来冒称可靠定位。未标注类别明确不解释为阴性。单类别真实Test结果及完整指标可查看。

Global仍默认，原五页未删除。区域图像与32对ROCO演示库独立，来源NIH官方分类test，但训练/验证/测试采用预先冻结的自定义患者划分。Pointing54.19%，中心点20%，结节/肺不张/气胸仍弱，软件只用于教学研究。绿框是人工标注而非预测框；热图不是诊断概率，也不等于像素级病变。

真实截图：控制面板（本地运行产物，公开包未包含：../outputs/phase3b/screenshots/01_grounding_controls.png）、原图/标注/训练前后响应（本地运行产物，公开包未包含：../outputs/phase3b/screenshots/02_grounding_responses.png）、Token响应（本地运行产物，公开包未包含：../outputs/phase3b/screenshots/03_token_response.png）、矩阵（本地运行产物，公开包未包含：../outputs/phase3b/screenshots/04_grounding_matrix.png）、回到原始Global（本地运行产物，公开包未包含：../outputs/phase3b/screenshots/05_original_global.png）。详细算法/数据许可/逐类结果见 [Phase3B实验](phase3b_experiments.md)。

最新验收：CPU单元38通过/2跳过，真实集成10通过/2跳过，GPU区域相关8通过；跳过项需要CUDA，GPU环境已实际测试。历史模型、缓存与旧全局检索保留。以下是Phase3A.5原操作记录与历史验收数字。

日期：2026-12-05。Phase 3A.5只做工程整合，不新增训练或性能结论。

## 启动

在项目根目录运行，选择一种环境，不必同时启动：

```powershell
.\.venv\Scripts\python.exe -m streamlit run workbench.py
# GPU环境，启动后左侧选择cuda
.\.venv-gpu\Scripts\python.exe -m streamlit run workbench.py
```

默认本机 http://127.0.0.1:8501 ，`./start.ps1`采用CPU环境。验收实例使用8503端口。新增依赖为项目环境内的pycocotools 2.0.11；浏览器测试可按 `requirements-ui-test.txt` 安装Playwright 1.51.0，脚本复用已安装Chrome，不下载浏览器。旧 `app.py` 和 `local_app.py`仍可单独启动；勿在相同端口运行两个服务。文件监听关闭，修改代码后须重启服务。

## 五个页面

1. **统一检索**：默认原始Frozen Global，输入英文医学文本或选择内置图像，设置Top-K，再按“开始检索”。四种全局查询支持原始/InfoNCE/Hard Negative模型；后两者没有超过原始模型。Local与融合支持文本搜图、图像搜文；图像搜图与图文联合仍用已有Global。中文自由查询未验证，会被明确拒绝。
2. **细粒度交互**：选图并输入英文句子或片段，按“计算细粒度交互”。点击Token单选，或多选Token组合；多选优先于单选。整体文本取所有有效Token的平均响应。特殊Token/纯标点/Padding排除，否定词和子词保留。图像列依次为原图、真实预处理裁剪网格、逆映射叠加；红框为当前响应最大Patch。展开矩阵与Patch最佳Token表查看原始相似度。否定词响应也只是相似度，不说明模型理解了否定关系。
3. **检索对比**：同一已提交查询三列显示Global、全演示库Local、Global候选内融合。结果有图像/图注/原值/名次变化；展开详情查看原配对、CUI、来源和数据版本。各方法分数未校准，不能把数值高低视为优劣。候选数小于Top-K时实际取Top-K，并写入已提交上下文。K/alpha仅供交互探索，不更改正式Validation参数或实验报告。比较页的双向查询固定原始Global，不使用Phase2投影。
4. **模型中心**：显示冻结双塔、两个历史残差投影头、未训练Local外推的架构与训练状态；读取已有正式评价、真实训练曲线。基础模型尚未载入时可点按钮实际统计195,902,721参数；两套Phase2各525,825可训练参数。Local新增训练参数0。Phase3A只有Validation结果，Test仍封存。
5. **数据准备**：显示MS-CXR与CheXlocalize的官方访问入口和当前限制，链接到准备文档；不上传影像、不接收账号密码、不制造标注。

页面切换保留已提交结果与文本草稿。修改表单后需再次提交，结果旁的上下文始终显示实际使用的查询；设备变化后旧设备结果不直接显示。首次查询载入模型，首次Local比较可能编码32对；之后复用内存/磁盘缓存。演示库32对不是正式Test候选库，不据此宣称泛化性能。

## 真实界面截图

以下为本机Chrome实际操作，不是设计稿：

- Global检索结果（本地运行产物，公开包未包含：../outputs/phase3a5/screenshots/01b_global_results.png）
- 三方法并排结果（本地运行产物，公开包未包含：../outputs/phase3a5/screenshots/02b_comparison_results.png）
- Token no 与响应/网格（本地运行产物，公开包未包含：../outputs/phase3a5/screenshots/03b_response_detail.png）
- 完整矩阵（本地运行产物，公开包未包含：../outputs/phase3a5/screenshots/03c_matrix.png）
- 模型中心（本地运行产物，公开包未包含：../outputs/phase3a5/screenshots/04_models.png）
- 数据准备（本地运行产物，公开包未包含：../outputs/phase3a5/screenshots/05_data_readiness.png）

响应例子仅证明真实界面链路，不证明文字与区域正确对应，不能称为病灶定位。

## 验收与复现

```powershell
.\.venv\Scripts\python.exe -m pytest -m "not integration" -q
$env:MEDDEEP_INTEGRATION='1'
.\.venv\Scripts\python.exe -m pytest -m integration -q
.\.venv\Scripts\python.exe -m scripts.check_workbench --device cpu
.\.venv-gpu\Scripts\python.exe -m scripts.check_workbench --device cuda
.\.venv-gpu\Scripts\python.exe -m pytest tests/test_maxsim.py tests/test_workbench.py -q
# 先启动端口8503，再运行真实Chrome验收
.\.venv\Scripts\python.exe -m streamlit run workbench.py --server.port 8503
# 另一终端
.\.venv\Scripts\python.exe -m scripts.check_workbench_browser
.\.venv\Scripts\python.exe -m scripts.report_workbench_checks
```

CPU单元35通过/1CUDA跳过、真实集成7通过/1CUDA跳过；最终GPU环境MaxSim/工作台10通过（包含设备切换），此前也单独验证设备切换1通过。区域接口追加5通过。CPU/CUDA各14组真实路径成功；CUDA设备切换测试实际加载GPU，不只是检查CUDA可用。报告位于 `outputs/phase3a5/`，CPU约10.50秒、GPU约23.32秒的smoke包含不同缓存状态，不能当作速度评测。12组全局查询的Top3 ID在两环境一致，最大分数差约7.12e-5；各环境内部历史全局回归保持不变。现有NumPy路径通过，未安装/宣称验收FAISS。

初始Token pills在AppTest的序列化失败，改用单选控件；浏览器DOM在重运行时替换曾导致截图失败，重启最终代码并等待渲染后通过。当前剩余依赖弃用警告，不影响通过结果。未完成事项：真实授权区域文件兼容验证、局部监督训练、独立区域定位评价；本阶段没有执行这些任务。
