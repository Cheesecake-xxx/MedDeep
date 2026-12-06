# 实际进度

## 最终增强 B–F（本地验收）

- 5000条Train特征与manifest/ID/数据revision严格对应。CPU环境32条重新编码与历史缓存的余弦最小图像0.99999988、文本0.99999982；仅抽样验证。产品缓存单独保存审计来源、原/新签名，原始缓存未覆盖；GPU使用同签名验证复制。
- 32/1000/5000三库CPU四模式真实测试通过，1000库5候选局部重排通过，GPU 5000库文本检索通过。图像类型为图注推断；标准与扩展只对候选计算局部特征。
- CPU/GPU ROI裁剪编码和图文检索通过；全图ROI与原全图检索排序一致测试通过。没有ROI相关性真值或Patch聚合验证，不宣称效果提升。
- 14类双语注册表保留八类区域监督、六类全局检索；固定中文精确匹配无需OPUS，否定表达不匹配。复杂翻译仍须人工核对。
- 新增[产品说明](docs/product_enhancement.md)、[贡献说明](docs/contributions.md)、[课程材料](docs/course_paper_materials.md)；版权许可原样保留。实际截图保存在本机 outputs/product_library/；未公开数据、权重和缓存。
- 初次并发回归在源码切换期间遇到构造函数签名不一致失败，原始日志保留 outputs/product_library/regression.xml；完成后全套CPU 68通过/5 CUDA跳过，RTX 5060环境相关测试26通过。概念选择首次浏览器检查折叠区因重渲染收起，已修复并在真实浏览器复验。

## 最终增强：阶段A进行中

- 新增真实概念响应对照和仅Train构建空间先验，已在validation多概念样本及CPU/GPU运行；数学单元2通过，浏览器实际显示通过。详见[阶段记录](docs/concept_contrast_progress.md)。
- 这只是阶段A初步验证；扩展检索库、ROI、14类概念及课程论文和最终发布尚未完成。CPU/GPU依赖签名不一致，需保证特征缓存隔离，不绕过检查。

## 2026-12-06 医学翻译质量完善（未完成独立人工审核）

- 新增八类术语别名保护、原译/保护建议/用户确认分离保存和不确定性、双侧、中度、解剖位置警告；模型不变。
- 56条模板案例均运行真实本地模型；词面筛查不能证明医学正确，程度及不确定性代理检查0/16。参考译文未经过独立医学人员审核，发布验收尚未完成。
- CPU首次全套62通过/1失败/5跳过：语言控件缺少help，补充后相关测试6通过，CPU最终全套63通过/5跳过；保留失败报告。真实浏览器中文修改确认检索通过，109项历史保护文件哈希一致。详细逐例与限制见[质量报告](docs/medical_translation_quality_20261206.md)。

## 本地中英检索（2026-12-05）

- 本机下载OPUS-MT，独立目录安装SentencePiece；推理严格local_files_only，CPU运行。英文检索保持原有路径；中文需要编辑确认，缺模型仅支持八类精确概念回退。
- 7条真实翻译及32对演示库检索对照发现多项医学术语误译，Top-5交集2至4项；术语、否定和左右侧提示不能替代人工校对，见[本地翻译说明](docs/local_translation.md)。
- 数学单元2通过；原四种检索模式及三模型回归1通过，固定概念回退真实检索通过。尚需扩大医学术语与否定例子的人工验证。

## 当前界面修正：模块帮助整合与主视觉融合（2026-12-05）

- 按用户最新澄清保留整体玫红，仅`.st-key-search_text`医学文本框修正为#FFF2F7背景/#44303D字色，未将全站玫红改粉。
- 移除按钮/图像/表格/折叠框上方的重复悬空问号，首页25个额外说明缩减为9个模块标题旁图标、悬空行0；详细说明整合到侧栏使用指南。原67个说明主题、重要参数help、中英切换保留。
- 专业入口和演示卡按钮已用浏览器几何数据核验对齐，演示标题简化并统一字级；不再为每个按钮保留独立问号行。
- 新透明主视觉通过内置image_gen生成：手、发光人形与扫描环直接叠在首页整片渐变画布上，不再独立封装为深色图片卡；明确装饰用途，非医学影像或模型结果。
- CPU完整59通过/5跳过；最终帮助及主题专项4通过，融合首页/发布/语言专项7通过。真实浏览器验证9个问号、0悬空行、卡片对齐、输入框计算样式、使用指南及七页中英导航。
- 最终Chrome11项通过：中英/1366px按钮底边误差<2px，首页9个说明入口/0悬空行，输入框字色、透明主视觉、指南和七页真实导航通过。英文卡片继承标题内边距造成高低差，已修正并复验。
- 模型、检索与科学图像不修改。说明与实际截图见[当前界面记录](docs/ui_cleanup.md)。

## 最新界面试版：Rose Medical Dashboard（2026-12-05）

- 参考用户提供的医疗仪表盘风格：深玫瑰渐变侧栏、柔雾粉画布、圆角白卡、医学主视觉、暖橙探索按钮；项目名称、七页路由、原有模型/检索/问号与中英切换保留。
- 首页四张概览卡展示4种实际检索任务、配置中的8类概念、7个导航页面及当前推理设备；不借用参考图的患者、收入、增长率等无关数字。
- 通过内置image_gen生成独立装饰插画并保存到项目；页面明确标注非医学影像和非模型响应。实际医学影像、矩阵、热图与人工框未染色。
- CPU完整59通过/5跳过，GPU及主题5通过，Chrome9项真实检查通过；1600桌面、1366笔记本及英文截图保留。109项受保护文件哈希保持一致。
- 原主题/前端文件已备份在本地outputs/rose_preview/before；这是可继续调整的视觉试版，不新增模型、训练或依赖。见[试版说明](docs/rose_dashboard_preview.md)。

## 最新补充：七页问号上下文帮助（2026-12-05）

- 新增67个中英双语说明主题，解释模块用途、操作和输出含义。控件使用原生help；模块、结果卡、图片、矩阵、表格、折叠框和按钮旁使用粉色问号，支持悬停、点击保持及键盘聚焦/Enter。
- `meddeep/ui_help.py`与`meddeep/help_texts.json`集中维护，复用既有主题和i18n展示层；模型与检索服务不接收帮助参数，无新依赖、训练或调参。
- CPU完整套件59通过/5 CUDA跳过，GPU相关14通过，Chrome真实交互10项通过。109项历史保护文件SHA256保持一致。
- 浏览器初验发现矩阵工具栏遮挡右侧问号，已将图片/数据区问号移左并正常点击复验。新增单元断言初次存在文案用词不一致，修正后完整回归通过；原始失败记录保留。
- 实际中英首页帮助截图、操作和边界说明见[上下文帮助](docs/context_help.md)及[验收记录](docs/evidence/context_help_checks.json)。

## 最新补充：中英界面切换（2026-12-05）

- 新增侧栏中文 / English切换，覆盖现有七页；原始导航值与推理参数保留。
- `meddeep/i18n.py`为独立展示适配器，`meddeep/translations.json`集中维护文案；不调用翻译API，不修改模型查询。
- 已提交查询和真实结果在语言切换后保持；Token选择、透明度和设备选择通过状态恢复保留。选项随任务/划分失效时恢复默认。
- CPU完整回归57通过/5跳过；GPU相关21通过，最终双语专项3通过（包含CUDA英文检索后切回中文）。Chrome七页12项实际检查通过，七张英文截图已保存。
- 109项历史受保护文件哈希保持一致；无新依赖、训练、算法或实验结果修改。完整说明见[中英界面](docs/ui_languages.md)。
- 完整套件首次运行暴露缺资源测试复用真实资源缓存的问题；已清理该测试的资源缓存、隔离前置状态，复验通过。首次失败XML保留在本地outputs/i18n/cpu.xml。


## Phase5纯UI视觉升级（2026-12-05）

- Soft Pink AI Studio已覆盖七页，新增集中configs/ui_theme.json与meddeep/ui_theme.py，原apply_style接口转发统一CSS。奶油粉白/白卡/玫瑰主交互、14px卡片、自绘线性图标、字体回退、分组侧栏/白字选中/设备状态、主功能与小入口、模型卡/系统卡均完成。
- 原导航值和全部输入/选择key保留，“数据准备”仅显示为“系统信息”；没有新增路由。全局检索/局部匹配/科学图像数据/矩阵色阶/人工框与CPU/GPU逻辑未变，未安装依赖或删除模块。
- 白字交互选用更深的#A94370（对比5.64），次级字#786171（白底5.60），修正原生caption0.6透明度。CSS只用data-testid、原生控件属性与项目卡片key，不依赖哈希类；图像无滤镜/透明度/混合模式改色。
- 原有完整测试运行：CPU44单元通过/2CUDA跳过，真实集成11通过/2跳过，GPU相关19通过；新增主题对比度/原配置镜像校验2项已包含单元。159个模型/算法/划分/历史报告/旧脚本/依赖文件SHA全部保持。
- 七页实际Chrome截图和矩阵、1280笔记本/小屏额外截图已保存outputs/phase5/screenshots，浏览器控件/导航/科学图像样式/响应式检查通过。可公开副本位于docs/assets/pink，其余含ROCO图片页面仅本地保留。详见docs/phase5_ui.md及outputs/phase5/regression_report.json。
- 修复视觉验收发现的根容器误加卡片、选中文字覆盖、caption透明度、笔记本长标题问题；科学矩阵截图GPU合成超时采用软件合成截图处理，没有修改矩阵。Phase4包和历史记录不覆盖，本次不重做研究或外部发布。

## Phase4最终交付完成：核心开发收尾（2026-12-05）

- 统一最终中英文名称。新增清晰首页、两项主要功能与三个无需上传的真实演示；青蓝统一样式、两列检索卡片/大图保存、专业参数折叠、资源/空状态说明。七页统一导航，原全部功能及历史兼容入口保留。
- 三个场景实际可运行：四种全局检索；可编辑英文文本/否定词/Token/Patch/MaxSim与两阶段对比；NIH独立Test成功00000398_003、失败00000147_001、退化00025787_027，支持概念切换、框和透明度。普通定位页不堆积实验指标，模型中心及专业区保留真实完整记录。
- Windows提供start.cmd/start_gpu.cmd与带Device/Port/CheckOnly的start.ps1；CMD无需更改PowerShell策略。CPU与CUDA启动只读检查通过，实际浏览器服务由最终启动脚本运行。两环境pip check通过，生成新的依赖闭包lock，历史lock不覆盖。
- 最终单元42通过/2CUDA跳过；真实集成11通过/2CUDA跳过；GPU相关19通过。真实Chrome完成14项查询/交互检查，页面异常0。新增发布允许清单、凭据检测、链接和无资源首页测试；数学合成数据不作为模型效果证据。
- 只读核对20项正式资产，原始基线缓存、Phase2/3B正式权重、既有评价及原始标注哈希全部保持。没有新增训练、模型、数据划分或评价调参。资源检查确认一个冻结大编码器共享、响应内存复用、已有特征缓存不改写；详细计时/内存只作单次运行检查，不作性能对比。
- README重写为最终项目说明，旧版归档docs/archive；补充系统架构、setup、demo_scenarios、repository_map、16点interview_guide、final_report、第三方引用与授权状态。公开紧凑摘要在docs/evidence，实际NIH界面图在docs/assets，原始完整训练/实验记录留在outputs各历史目录。
- 本地公开仓库与ZIP采用允许清单，不打包data/checkpoints/indexes/outputs/虚拟环境/凭据/ROCO影像媒体。保留负结果与失败摘要，扫描和内部文档链接检查后本地Git初始化；没有配置remote或推送外部GitHub。原始源码未由权利人指定通用开源许可，未擅自授予MIT；第三方条款单独记录。
- 一次性公开接口探测脚本归档scripts/archive；仍有效的app.py与local_app.py不删除。未知本地文件不批量清理，正式资产不删除。发布副本只对未分发产物的旧链接做明确“仅本地”说明，原文档保留。
- 最终验收与发布清单在outputs/phase4；可公开的检查摘要在docs/evidence/final_checks.json。局限：没有新的临床/开放词汇能力，完整资源未迁移到另一台新Windows机器验收，未外部推送GitHub。项目核心开发正式结束，后续仅维护与展示。
- 导出源码在独立目录、不含数据/权重的条件下再次验收：40单元通过/4跳过。初版缺outputs空目录造成临时目录创建失败，补齐四个.gitkeep占位后修复；失败XML保留，最终公开包不含运行资产。CPU/GPU调用资源探针确认共享冻结编码器、缓存不改写；只作运行检查。

## Phase 3B 区域监督训练与集成完成（2026-12-05）

- 按新用户授权开始NIH区域监督，不重开Phase2/3A调优或ROCO Test。官方公开Box页面正常下载原始CSV/FAQ；旧直接下载端点403后未绕过控制。公开镜像CSV与官方原件SHA256完全一致（0bbfea9d…0c95b）；984框与timm镜像类别/坐标逐项核验（float32误差容限1e-4）。FAQ Q04允许使用并要求来源、NIH致谢、论文引用；已记录。
- 仅下载880张有框1024×1024 JPEG影像，57,588,983字节，984框、726患者、8类。镜像是原PNG的有损JPEG重编码，不冒称像素完全相同。original_width/height是源采集尺寸，不用于1024坐标框；实际尺寸与映射已核验。
- 固定seed42稀有类别优先的患者分组划分：Train508患者/609图/680图像—概念样本，Validation109/130/149，Test109/141/155。患者、图像、跨split图像SHA无交叉；所有8类各split均有样本。来源均为NIH官方分类test，明确为自定义定位划分，不做官方协议性能宣称。
- 真实冻结768维Patch特征与8条类别提示已缓存，RTX5060提取880图耗时50.65秒。独立Text/Patch MLP各为LayerNorm→Linear768,256→GELU→Dropout.1→Linear256,128，归一化后Token-Patch点积/有效Token均值/固定温度.07空间softmax。462,592可训练参数，不复用Phase2头。
- 同类别真值框先按真实Resize/CenterCrop变换，再以连续并集与16×16格重叠面积构造软标签。只监督已标注图像—类别对，不将其他疾病或未标注区域解释为明确阴性。实现AdamW、cosine scheduler、梯度裁剪、早停、best/last和含optimizer/scheduler/RNG的恢复。
- 先32训练/16验证样本运行2轮smoke，通过后正式680/149运行11轮，验证空间CE选第3轮（4.08106），耐心8轮早停。正式训练调用约12.75秒，轻量头读取缓存，不包含首次图像提取；所有曲线/配置/权重保留。
- 模型与协议锁定后一次独立Test：原局部/监督后Pointing=2.58%/54.19%，框并集内响应质量4.59%/33.67%，最高40个Patch区域覆盖10.87%/82.72%；中心点20%。没有预测框，未报BBox IoU。心脏增大100%但仅22个样本；结节25%、肺不张27.27%、气胸33.33%，不能宣传可靠通用定位。按固定顺序导出3改善/3失败/1退化案例，未隐藏失败。
- 增加“医学概念定位”第六页，原五页全部保留。支持内置NIH影像、八类提示、原图/未监督/监督响应、人工框开关、Token和矩阵、透明度、真实指标和原检索回退。未标注类别明确不判断阴性；不接收任意自由短语定位。
- CPU单元38通过/2CUDA跳过，真实集成10通过/2CUDA跳过；GPU区域数学/真实模型/页面8通过。真实Chrome操作新页面、Token、矩阵、回退旧Global通过。历史全局缓存及Phase2 best/last权重哈希与Phase3A.5记录保持一致，原检索回归通过。案例/截图/报告在outputs/phase3b。
- 产物：configs/phase3b.json；meddeep/grounding*.py；scripts中的NIH数据、划分、缓存、训练、评价、案例导出与UI验收脚本；data/phase3b；indexes/phase3b；checkpoints/phase3b/{smoke,alignment}。见docs/phase3b_experiments.md。当前核心AI阶段结束；没有继续找新方向、训练大模型或宣称SOTA。

## Phase 3A.5 产品整合完成（2026-12-05）

- 新增 `workbench.py`、`meddeep/workspace.py`，保留原入口及全局检索实现。五页统一导航，默认 Frozen Global，四种全局检索、双向全库 Local、候选内融合、同查询三列对比、原始配对/来源详情、四模型真实记录中心全部实际运行。Local/融合不宣称提升。
- 独立细粒度交互页支持 Token 点击、多 Token 片段、否定词保留、14×14 网格、完整矩阵、双向最佳索引、全局/局部分数与原图坐标响应叠加。页面明确声明不是经区域标注验证的定位。缓存跨页面复用；查询缓存上限64，逐样本缓存键绑定规范记录/模型/预处理版本，排名字段不进入键。
- CPU 和 RTX 5060 各跑通14组真实路径，耗时10.50秒/23.32秒（包含各自缓存状态，不作速度对比）。GPU环境的运行时签名不同，派生库写入 `indexes/workbench/`；旧 `indexes/base/train/features.npz` 与两套训练模型的 best/last checkpoint 前后 SHA256 全相同。基础模型实测195,902,721参数，冻结。
- 验收：CPU单元35通过、1 CUDA跳过；真实集成7通过、1 CUDA跳过；最终GPU环境MaxSim/工作台10通过（含CUDA设备切换）；区域接口追加核验5通过。无合成数据的真实模型/界面验收读取32对内置数据。公开格式合成样例仅用于区域接口边界检查。
- 真实 Chrome 五页浏览、查询、Token点击已通过，页面异常0。截图与 `unit.xml` / `integration.xml` / `gpu.xml` / `gpu-device.xml`、CPU/CUDA smoke、浏览器报告位于 `outputs/phase3a5/`。使用 `start.ps1` 或 `streamlit run workbench.py`；旧入口可独立回退。
- 区域数据代码准备：MS-CXR COCO框校验、显式短语字段、核验患者映射、患者级泄漏检查；CheXlocalize官方多边形/COCO RLE、患者ID命名校验；框/分割与预处理裁剪映射。尚无合法完整文件的真实兼容验收，不声称已经准备好训练数据。
- 失败与修复：初始 Token pills 在 Streamlit 1.45 AppTest 中序列化异常，替换为可点击单选并通过状态回归；浏览器早期截图遇到重运行DOM替换，增加渲染等待并重启禁用文件监听的服务后复验。依赖只有弃用提示，无未解决测试失败。
- 本轮没有训练、没有新模型性能评价、没有重开Phase3A Test。区域数据授权/真实文件验收、区域训练及定位指标均未完成，详见 `docs/phase3b_data_readiness.md`。局部模型继续遵循Phase3A停止结论。

## Phase 3A MaxSim 验证完成：停止扩展（2026-12-05）

- 独立实现预训练投影外推、原始768维诊断对照、双向 MaxSim、完整 Token/Patch 对应索引、mask/权重、逐样本局部缓存、全局召回后局部融合重排。未更新任何预训练权重，未复用 Phase 2 残差头，未改动原始 app.py 或全局检索实现。
- 在现有官方去污染 Validation **1,000 查询 × 1,000 候选**完成双向全库比较；K=10/50/100，alpha=0/.25/.5/.75/1，完整36行比较已保存。只在 Validation 开发与选择，无 Phase 3A Test 评价。
- Global：文本→图像 R@1=.607 / MRR=.722784；图像→文本 .572/.704276。512维 Local MaxSim：分别 .413/.567567 与 .343/.495008。原始768维诊断 R@1仅 .003/.002。
- 最佳非平凡融合 **K10、alpha=.75**：文本→图像 .600/.718500，图像→文本 .582/.704079。R@1变化95%查询级Bootstrap区间分别为[-.019,+.005]、[-.007,+.027]；MRR变化区间也均跨0。每种配置的四项指标均保存2,000次配对Bootstrap区间，未隐藏其他网格配置。
- 存在配对信号：配对/随机错配区分AUC为 .985975/.989544；但随机错配更容易，不能据此宣称局部区域对齐。Global/Local候选对Spearman相关 .65262/.72837，融合未显示可靠增量。
- **按用户停止条件停止进一步复杂化，Test保持封存，不开始局部监督训练。** 没有新训练checkpoint；没有把响应解释为病灶定位。没有继续扩展网格寻找提升。
- 已导出真实改善/恶化/失败案例，每个Token的响应图、整体14×14响应、完整矩阵、原图及坐标变换信息在 `outputs/phase3a/responses/`。图像已经查看，固定[-1,1]颜色，不逐图放大；CenterCrop不可见区域不染色。
- 新增独立 `local_app.py`，可切换内置图像、英文查询、Token和透明度。原始主界面与模型切换保持不变。双向两阶段原型入口 `meddeep/retrieval/local_service.py`。
- CPU单元 **30通过、1个CUDA测试按预期跳过**；GPU独立MaxSim测试 **6通过**，含CPU/GPU数值一致性。真实集成 **4通过**（51.95秒），含两项原界面回归、全局历史结果一致、双向两阶段与Token切换。旧Validation全部Global名次与Phase2记录完全一致；Python编译检查通过。
- 主要产物：`configs/phase3a.json`、`outputs/phase3a/{validation_results.json,validation_scores.npz,comparison.md,cases.json,decision.json,token_response_analysis.json}` 和测试XML。详细数学、全部主要指标及局限见 `docs/phase3a_experiments.md`。

## Phase 3 前三项可行性审计（2026-12-05）

- 按最新用户要求升级项目定位为细粒度医学视觉语言检索与定位；本轮只执行中间接口审计、真实输出验证和区域数据访问核实，再汇报可行性。未提前训练或扩建界面。
- CPU / RTX 5060 均实际读取 3 张内置真实 ROCO 图像与对应图注，并附一条否定词查询测试。Token hidden states [4,256,768]；ViT 序列 [3,197,768]，去 CLS 后 [3,196,768]，14×14 网格。
- 有效文本 Token 数 6/25/13/5，特殊 Token/Padding/纯标点排除，保留 no、or、数字、短词与 WordPiece。原始和归一化特征、预训练投影外推 512 维特征、mask、offset 和网格坐标均真实保存。
- 两端由中间输出重建的全局特征与原 encode_text / encode_image 最大误差均为 0。未复用 Phase 2 全局残差头；768 维相同不证明局部对齐，512 维外推也尚未验证 grounding。
- 产物在 `outputs/phase3/audit/{cpu,cuda}/`，可复现脚本 `scripts/audit_local_features.py`，针对真实产物的维度、单位范数、mask 和网格测试在 `tests/test_local_feature_audit.py`。
- MS-CXR 官方要求认证、CITI 培训及 DUA，影像还需 MIMIC-CXR/JPG 合法访问；未下载受限内容。CheXlocalize 为合法备用，但完整数据门户也涉及访问/条款流程，新 Redivis 动态权限未验证；公开 sample 不是正式独立基准。当前未获得经验证可用于完整局部训练的区域数据。
- 接口和访问的完整证据、裁剪几何风险与后续路线见 `docs/phase3_feasibility.md`。现有默认检索实际为 NumPy，FAISS 不能宣称已验收。Phase 1/2 数据、权重与结果均保留。

## Phase 2 实际交付（2026-12-05）

**已完成真实训练、全量 Test 对比和工程集成。结论：两个训练模型均未超过 Frozen BiomedCLIP，原始模型保留为默认。**

### 实际数据与审计

- 正式使用 **Train 5,000 / Validation 1,000 / Test 9,927**，不是以 Phase 1 的 32 对演示库作为正式训练/测试基准。数据与特征均在独立 `phase2` 目录。
- 从同一 HF 数据集发布者的固定 commit 读取小型 CSV 和 PMCID 映射，再选择性逐图下载，未下载完整 18GB 镜像。固定种子与所有选择 ID 保存在 `data/phase2/selection.json`。
- 实读 train CSV=59,962（与论文 59,958 有四条差异，未臆断删除）；validation=9,904，其中一条仅含 U+202F 空白的图注显式排除；test=9,927。来源核验及 JPEG/HF 的极小像素差异见 docs/sources.md。
- 先排除跨官方 Validation/Test 的 PMCID 和精确规范化图注重叠，再随机选择。初步全量审计找到 8 对近重复图注，在任何训练前替换 Train 5 条、Validation 3 条，并归档旧清单与临时基准；Test 内容和顺序未变。
- 最终跨 split 的 ID、PNG SHA256、规范化图注、PMCID 交集全部为 0。近图注候选 0；弱平均哈希碰撞候选 76 组，进一步严格图像差异检查无匹配。该近重复检查不是语义等价或预训练独立性的完整证明。
- 15,927 条选中记录均有 PMCID；CUI 空列表为 Train 32、Validation 13、Test 105 条，未填造标签。审计门禁 `passed_training_gate=true`，见 `outputs/phase2/data_audit.json`。
- 三路冻结缓存完整：[5000,512]、[1000,512]、[9927,512] 图文特征。替换后只重新编码 5+3 对，其余分别命中 4,995/997 缓存。Test 特征实际编码 9,927 对，用时约 322.3 秒。

### 实际模型与训练

- BiomedCLIP 两个 Transformer 编码器冻结。文本、图像各有独立 `512 → 256 → 512` 残差 MLP，GELU、Dropout=0.1、末层零初始化、输出 L2 归一化。两路隐藏维度与 dropout 可独立配置。
- 自主实现对称 InfoNCE、可学习温度（初始 0.05）、AdamW（lr=1e-4）、CosineAnnealingLR、batch=64、梯度裁剪、Early Stopping 与完整 checkpoint 恢复。
- **B：基础 InfoNCE，实际 7 轮，最佳第 2 轮。C：加入困难负例，从相同初始化独立训练，实际 7 轮，最佳第 2 轮。** 均每轮使用 5,000 对，patience=5 提前停止，未虚称跑满 30 轮。
- 真实使用 RTX 5060 Laptop GPU，torch 2.9.1+cu128 / torchvision 0.24.1+cu128；可训练参数 **525,825**。GPU 环境为项目 `.venv-gpu`，复用已有 CUDA runtime，未修改原 conda 环境。CPU `.venv` 保留。
- 训练/验证循环耗时 B 约 7.145 秒、C 约 8.259 秒，**不含特征提取、初始化、负例挖掘和绘图**。轻量头只读取已缓存向量，未重训 Transformer。真实每轮日志在 `outputs/phase2/{infonce,hard}/history.json`。
- 仅从 Train 挖掘双向 top-4 困难负例，排除正确配对、相同图像、图注、PMCID 和高疑似正例；保存 ID、分数和规则。额外排除 712 个同来源/精确重复有向对和 3,976 个高疑似正对；CUI 仅为弱信号。
- 最终 Test 之前已锁定配置、B/C 最佳 checkpoint SHA256 与选模规则，见 `final_protocol.json`。UI 训练模型按 Validation 选择 C，未根据 Test 改选模型或调参。

### 全量 Test 真实结果（每方向 9,927 查询 × 9,927 候选）

| 模型 | 方向 | Recall@1 | Recall@5 | Recall@10 | MRR | Median Rank |
|---|---|---:|---:|---:|---:|---:|
| Frozen | 文本→图像 | 0.301803 | 0.573789 | 0.688426 | 0.428685 | 4 |
| Frozen | 图像→文本 | 0.290219 | 0.567745 | 0.685907 | 0.419565 | 4 |
| InfoNCE | 文本→图像 | 0.289715 | 0.561197 | 0.673517 | 0.416426 | 4 |
| InfoNCE | 图像→文本 | 0.274705 | 0.543568 | 0.662134 | 0.401362 | 4 |
| Hard | 文本→图像 | 0.292133 | 0.561096 | 0.674323 | 0.418620 | 4 |
| Hard | 图像→文本 | 0.279339 | 0.549008 | 0.667573 | 0.406481 | 4 |

上述指标使用完整库计算，不是 batch 内准确率。C 的 R@1/MRR 略好于 B，但两者均低于 Frozen；C 的文本→图像 R@5 还略低于 B，不能宣称全面提升。单种子结果不证明稳健性；配对召回不等于医学相关性，PMC 预训练重叠未知。完整 Validation/Test 表、失败查询前十候选和名次保存在 `outputs/phase2/`。

### 软件与实际验收

- 原始/训练模型切换、同查询同候选库对比、三种基础检索与图文联合查询均已接入。联合查询仅为归一化向量加权，不宣称逻辑条件推理。原始模型始终为默认并可回退。
- 交互界面保留 32 对演示库；正式指标来自独立 1,000 / 9,927 候选库，界面明确区分。
- 实际 CPU 原生环境（32 对）、CUDA 环境（Validation 1,000 对）、CUDA 环境强制 CPU（同一 Validation 1,000 对）均完成原始与训练模型四种检索验收；见 `retrieval_*_check.json`。
- **24 项测试通过（22 单元 + 2 真实 UI 集成），40.40 秒**。覆盖实际模型切换、同查询对比、联合查询、原模型回退和禁网条件；恢复单测验证 optimizer/scheduler/shuffle/Dropout RNG 恢复后最终参数逐位一致。合成测试张量仅用于工程验证。
- 训练曲线实际生成并已逐图查看；`pip check` 在 CPU/GPU 环境均通过；Python 编译检查通过。当前本机服务已使用 Phase 2 代码重启，地址 `http://127.0.0.1:8501`，首页和健康端点均实际 HTTP 200。最终样本数、权重/协议哈希和原始库保留检查通过，见 `outputs/phase2/verification.json`、`server_check.json`。

### 主要文件与下一步

- 配置/协议：`configs/phase2.yaml`、`docs/phase2_protocol.md`、`outputs/phase2/final_protocol.json`。
- 算法：`meddeep/models/projection.py`、`meddeep/losses/contrastive.py`、`meddeep/training/{engine,mining}.py`。
- 数据/评价：`meddeep/data/{benchmark,audit}.py`、`meddeep/evaluation/{retrieval,experiment}.py`。
- 权重：`checkpoints/phase2/infonce/{best,last}.pt`、`checkpoints/phase2/hard/{best,last}.pt`。
- 结果：`comparison.json`、`comparison.md`、`*_validation.json`、`*_test.json`、`error_analysis.json`、真实曲线和 `all-tests.xml`。
- 后续优先用验证集研究更小学习率、残差约束/蒸馏、温度消融、多随机种子和假负例过滤；当前 Test 已使用，不再用它选择改进。Phase 3 可在稳定原始模型上接入 MMR、PCA/UMAP 与独立 NFCorpus；集合排序仍未实现。

## 2026-12-05 开始

- 空目录；Windows 11，32 个逻辑处理器，约 15.7 GiB RAM；RTX 5060 Laptop 约 8 GiB，驱动 596.11。
- 系统默认 Python 3.13.9 不含 PyTorch。选用已有 Python 3.11.15 创建项目独立 .venv，安装 CPU PyTorch 以控制下载量；不改动原 conda 环境。
- 普通沙箱网络报 WinError 10013，提升权限后 Hugging Face API 返回 HTTP 200。
- 已确认 HF 数据字段 image/image_id/caption/cui，官方 train/validation/test 独立存在；真实 revision 已写入配置。
- 开始时下载、模型编码、检索与 UI 待验证；最终验收结果如下。

## Phase 0 验收完成

- 项目 `.venv` 使用 Python 3.11.15；安装 torch 2.8.0+cpu、torchvision 0.23.0+cpu、OpenCLIP 2.32.0、transformers 4.48.3、datasets 3.5.1、Streamlit 1.45.1；实际完整依赖见 requirements-lock.txt。`pip check` 通过。
- `outputs/environment.json` 已记录 CPU、内存、GPU 驱动、磁盘、依赖。安装 CPU wheel 后 `cuda_available=false` 是预期；本轮没有验证 CUDA 推理。
- 固定模型 revision `9f341de24bfb00180f1b847274256e9b65a3a32e`；权重 783,705,670 字节，完成官方 LFS SHA256 校验。文本配置 revision 也已固定；本地 tokenizer 和配置不依赖在线推理 API。
- 使用 `datasets.load_dataset(..., streaming=True, batch_size=8)` 从固定 ROCOv2 revision 的官方 train 成功保存 32 对图文。没有使用 viewer 备用路径，没有下载完整数据集。
- 真实文本编码形状 [1,512]，范数约 0.99999994；随后完成全部 32 对图像和图注编码，双塔真实推理通过。

## Phase 1 小规模闭环验收完成

- 数据位于 `data/rocov2/train/`，有 32 张真实 PNG、manifest.jsonl 和 provenance.json；每条保留原始 ID、图注、CUI、split、revision、图像 SHA256 与许可来源。未提供的逐图论文 ID、链接和许可为 null。
- 原始图文特征位于 `indexes/base/train/`，两路形状均 [32,512]，所有向量有限且 L2 单位化；有序 ID 与 manifest 内容哈希一致。
- 首次构建：编码 32、命中缓存 0，CPU 用时 24.253 秒；见 `outputs/first_build.json`。
- 再次构建：编码 0、命中缓存 32，用时 1.318 秒；不实例化模型、不重复编码，见索引 build_report 和 outputs/build_*.json。
- `scripts.smoke` 三种真实检索通过：英文以文搜图、内置图像搜图注、内置图像搜图像；最后一种排除自身。案例与双向配对指标见 `outputs/smoke_results.json`。
- 当前 32 对 train 演示库：双向 Recall@1 均 0.84375、Recall@5/10 均 0.96875；文本→图像 MRR=0.908854，图像→文本 MRR=0.889453。只验证流程，不是独立测试结论。
- Streamlit 提供三种搜索、中英对照示例、内置图像选择、Top-K、真实图片/图注/CUI/分数/来源详情、运行验证页签；中文自由文本明确提示未验证，训练状态显示“暂无训练记录”。
- 单元测试 **13 passed**；包含数学、稳定排序、自排除、缓存复用、损坏缓存修复、内容变更、元数据顺序错位、中断续跑与新增样本增量处理。合成测试张量仅用于工程不变量检查。
- 真实 UI 集成测试 **1 passed**（28.66 秒）：AppTest 实际触发三个检索模式和中文输入提示；测试中禁用 Requests 网络调用，真实本地推理成功。报告在 `outputs/unit-tests.xml` 和 `outputs/integration-tests.xml`。
- `compileall` 通过。Streamlit 本机服务 `http://127.0.0.1:8501` 首页和 `/_stcore/health` 均 HTTP 200，健康正文为 ok；见 `outputs/server_check.json`。当前服务禁用文件监听。
- 数据审计：32 对中无相同规范化 RGB PNG SHA256，无图注字符相似度 ≥0.90 的配对；32 条均缺论文 ID。尚不能审计跨 split、同论文来源、感知近重复图像或排除预训练重叠。

## 已解决的问题与实际限制

- 下载在约 128 MiB 处断开：使用 HTTP Range 从保留的 .part 继续，最终完成并通过官方校验；加入连接重试。
- Windows pip 用 GBK 读取 requirements 的中文注释时报错：改为 ASCII 注释；命令使用 PYTHONUTF8 保证终端中文输出。
- pytest 系统临时路径过长：将测试临时目录配置为项目 `outputs/pytest-tmp`，不修改系统长路径设置。
- 首次在依赖安装尚未结束时执行读取，曾报 datasets 未安装；等待安装完成后同一官方 streaming 接口成功，不因此更换路线。
- 普通沙箱禁止网络和回环套接字；下载与 HTTP 验收在自动批准的联网进程执行。初次沙箱服务未监听，已结束；当前服务运行在允许本机监听的进程。
- 本轮只使用 train 演示库，没有下载官方 validation/test；没有训练、调参、困难负例挖掘或独立泛化评估。FAISS 未安装，仅验证 NumPy 和 FAISS 缺失时兼容路径。viewer、GPU 推理尚未实际验收。
- HF 镜像与 Zenodo 许可标注不同，原文级许可缺失；模型 intended use 为研究与复现。详见 docs/sources.md。

## 启动与复验

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
# 或 ./start.ps1
.\.venv\Scripts\python.exe -m scripts.smoke
.\.venv\Scripts\python.exe -m pytest -m "not integration" -q
$env:MEDDEEP_INTEGRATION='1'
.\.venv\Scripts\python.exe -m pytest -m integration -q
```

## Phase 1 结束时的后续计划（历史记录）

Phase 2 先从官方 train/validation/test 各自建立独立 manifest，扩大到 debug 规模并补充跨 split 泄漏审计，再训练小型残差投影、对称 InfoNCE、困难负例与消融。MMR、图文融合、PCA/UMAP、NFCorpus 和神经集合排序留待后续阶段，本轮未提前开始。
