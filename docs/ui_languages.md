# 中文 / English 界面切换

在侧栏顶部的 **Language / 语言** 中选择 **中文** 或 **English**。默认中文，语言保存在当前Streamlit会话中，覆盖首页、统一检索、医学概念定位、细粒度交互、检索对比、模型中心和系统信息七页。

![实际英文首页](assets/pink/09_english_home.png)

这是界面语言切换，不是医学查询自动翻译。查询仍应输入英文；中文自由文本沿用原有阻止提示。原始图注、医学概念提示、分词结果、数据来源、模型数值和调试JSON保持原始内容；模型名称、CPU/CUDA名称与科学色阶保持不变。

## 实现与状态

- `meddeep/i18n.py`：显式展示适配器，仅在四个前端模块中使用；没有修改Streamlit全局API或算法模块。文案从`meddeep/translations.json`读取，静态文案和动态ID/数值周围的固定文本集中维护。
- `workbench.py`：新增语言选择；原始路由和检索任务值不变。选项通过`format_func`翻译显示名，回调接收原值。
- `meddeep/product.py`、`meddeep/grounding_ui.py`、`meddeep/ui_theme.py`：共用同一适配器，覆盖首页卡片、模型卡、区域页面、提示、指标表头和CSS导航分组标题。
- Streamlit的控件标识包含label。切换翻译时，适配器恢复既有键值，保留已提交查询、模型输出、当前页面、设备、Token选择与透明度；任务或划分改变使选项失效时恢复默认选择。
- 原始配对、数组、权重、数据划分、缓存签名、检索排序和CPU/GPU计算不经过翻译层。无新运行依赖，无新训练或参数调优。

## 实际验收

| 验收 | 结果 |
|---|---|
| CPU完整既有及新增测试 | 57通过，5项CUDA跳过 |
| GPU相关回归 | 21通过 |
| 最终双语专项（GPU环境） | 3通过，含英文CUDA检索切回中文、结果与设备保持 |
| Chrome七页实际交互 | 12项通过；七页正文无未翻译中文界面文案 |
| 历史受保护文件 | 109项SHA256一致 |

新增`tests/test_i18n.py`验证原始导航值、提交查询、真实检索结果、否定词Token、矩阵、片段选择、透明度以及CUDA设备的保持。已有测试继续检查四种检索、模型切换、区域响应、CPU/GPU一致性和坐标映射。

完整套件首次运行中，缺资源测试复用了先前已缓存的真实Workspace，未进入预期错误分支；补上该测试资源缓存隔离后，完整复验通过。首次失败报告保留在本地`outputs/i18n/cpu.xml`；最终报告为`cpu-delivery.xml`。其余警告来自现有第三方弃用提示。

实际浏览器脚本为`scripts/check_bilingual_ui.py`，使用本机已有Chrome和Playwright，检查真实检索、NIH三图响应、Token-Patch矩阵、三列检索对比及双向语言切换。本地完整截图保存在`outputs/i18n/screenshots/`；公开仓库只附无第三方医学影像的英文首页。汇总见[验收记录](evidence/bilingual_ui_checks.json)。

## 启动

```powershell
.\start.ps1
# CUDA环境
.\start.ps1 -Device cuda
```

更新后重启Streamlit并刷新浏览器，即可在侧栏选择语言。历史入口app.py/local_app.py继续保留，统一七页界面的推荐入口仍为workbench.py。
