# 论文图表及证据清单

以下是选图与制表计划，不代表已新生成图或新增实验；展示患者影像前需核对相应数据许可和出处。用于正文的表格须标明来源、分母、单位与评估划分。

| 编号 | 计划内容 | 现有真实来源 | 状态及注意 |
|---|---|---|---|
| 图 3-1 | 系统总体架构 | [架构说明](../architecture.md)、[课程材料](../course_paper_materials.md)、`workbench.py` | 已有 Mermaid，可据源码重绘；区分预训练、训练头与交互模块 |
| 图 4-1 | 全局双塔及残差投影 | `meddeep/models/biomedclip.py`、`meddeep/models/projection.py` | 待绘；以真实维度和冻结状态为准 |
| 图 4-2 | Token–Patch / MaxSim 与两阶段检索 | `meddeep/retrieval/late_interaction.py`、[Phase 3A](../phase3a_experiments.md) | 待绘；局部投影未接受区域训练 |
| 图 4-3 | 真实框到 Patch 软目标与局部双头 | `meddeep/grounding.py`、`meddeep/grounding_features.py`、[Phase 3B](../phase3b_experiments.md) | 待绘；重叠框求并集，真实 Resize/Crop 映射 |
| 图 5-1 | 工作台首页 | [实际截图](../assets/pink/16_final_home.png) | 存在；人物/手为装饰图，不是医学响应 |
| 图 5-2 | ROI 全图与局部检索 | `outputs/product_library/final_roi.png`，`outputs/product_library/roi_example.json` | 本地真实截图及例子；无相关性真值，公开使用需审查图片许可 |
| 图 6-1 | Phase 3B 训练曲线 | [训练曲线](../assets/training_curve.png)、`outputs/phase3b/alignment/history.json` | 已有；训练 11 轮、最佳第 3 轮 |
| 图 6-2 | 区域响应改善及失败 | [改善](../assets/improved_0_00000398_003_Cardiomegaly.png)、[失败](../assets/failed_0_00000147_001_Atelectasis.png)、`outputs/phase3b/cases/index.json` | 真实案例，保留失败和人工框图例；不得将个例当总体 |
| 图 6-3 | Token–Patch 响应示例 | `outputs/phase3a/responses/`、`outputs/phase3a/cases.json` | 本地目录下真实案例；Phase 3A 图仅是未监督局部相似度 |
| 表 3-1 | 功能与支持范围 | [产品说明](../product_enhancement.md)、`meddeep/translation.py` | 8 类区域监督与 6 类全局检索分开 |
| 表 4-1 | ROCO 与 NIH 数据划分 | [事实清单](fact_sheet.md)、[Phase 2](../phase2_protocol.md)、[Phase 3B](../phase3b_experiments.md) | 不混淆产品库、官方划分及自定义患者级划分 |
| 表 4-2 | 训练配置和参数量 | [实验](../experiments.md)、[Phase 3B](../phase3b_experiments.md)、`outputs/phase3b/alignment/history.json` | 区分冻结基座与可训练头；注明设备 |
| 表 6-1 | ROCO Test 全候选双向结果 | [实验](../experiments.md)、`docs/evidence/experiment_summary.json` | 六行；R@1/5/10、MRR 与 9,927 候选 |
| 表 6-2 | Phase 3A Validation 局部、全局和融合 | [Phase 3A](../phase3a_experiments.md)、`outputs/phase3a/validation_results.json` | 含负结果及 Bootstrap；未做该阶段 Test |
| 表 6-3 | NIH Test 区域指标与逐类 Pointing | [Phase 3B](../phase3b_experiments.md)、`outputs/phase3b/evaluation.json` | 155 图像—概念对、109 患者；Top20 为 40 格，非 BBox IoU |
| 表 6-4 | 翻译开发案例与限制 | [翻译质量](../medical_translation_quality_20261206.md)、`docs/evidence/medical_translation_56_20261206.json` | 词面代理及误译，非医学专家审核准确率 |

最终图号、表号随撰写调整。`outputs/` 和数据通常未包含在公开仓库；先核对实际文件与数据许可，禁止伪造缺失图或把素材图当模型输出。
