# MedDeep 开发计划与验收

## 最终状态：核心开发结束

2026-12-05 Phase4最终产品、三个内置演示、Windows CPU/CUDA启动、许可/公开仓库整理、完整README、面试资料及最终报告已完成。没有增加训练或改变算法路线。最终42项单元、11项真实集成、19项GPU相关通过，CPU的CUDA项目按预期跳过，Chrome14项实际交互通过。历史研究结果与资产保留，后续仅维护与演示；以下阶段规划作为历史记录保留，不自动开启新范围。详见docs/final_report.md。

Phase3B核心算法阶段已按新授权完成：NIH公开880图/984框核验，自定义患者级划分，独立双局部头真实GPU训练11轮/最佳3，独立Test与CPU/GPU/工作台集成验收。未改Phase2/3A调优结论。当前不继续扩大AI技术范围；交付与局限见docs/phase3b_experiments.md，后续仅维护、课程演示与文档整理。

Phase 3A.5：已按用户新授权完成现有成果的产品整合，不扩大模型研究。统一工作台、对比、响应、模型中心与区域接口准备已验收；保留Phase3A停止结论，不自动启动局部训练或打开Test。下一步仅在合法获得区域标注且明确新研究协议后进行真实文件验收。当前交付见 docs/product_guide.md 与 docs/phase3b_data_readiness.md。

Phase 3A 本轮已完成：独立MaxSim、局部缓存、双向两阶段原型、响应图及Validation全库网格/Bootstrap评价。增量门禁未通过，按用户要求停止，保留Test封存与原始默认模型；局部监督训练和更复杂交互不自动启动。详见 docs/phase3a_experiments.md。

最新 Phase 3 路线由用户调整为 Global Retrieval → Token-Patch Late Interaction → 有真实区域监督的局部对齐。当前先完成第 1–3 项前置审计并汇报，后续以 docs/phase3_feasibility.md 为依据。历史 MMR/集合排序规划不再作为当前主线自动执行。保留所有 Phase 1/2 成果。

当前用户已授权执行 Phase 2。Phase 0/1 的演示链路保留；Phase 2 先完成来源审计和 Frozen Validation 再训练，最终 Test 在超参和版本锁定后评价。

2026-12-05：Phase 0 与 Phase 1 的 32 对真实小规模闭环已通过 CPU 运行、13 项单元测试、1 项真实 UI 集成测试和本机 HTTP 验收。范围与证据见 PROGRESS.md，尚未进入 Phase 2。

2026-12-05 Phase 2：已完成 5,000 / 1,000 / 9,927 真实数据的确定性抽样与去污染、冻结基准、两种残差投影训练和全量 Test 对比。B/C 均实际训练 7 轮、最佳第 2 轮，均未超过 Frozen。24 项测试通过，CPU/CUDA 四种检索验收通过。原始模型保留默认；图文融合与模型对比已前移完成，MMR 和集合排序仍待 Phase 3/4。

| 阶段 | 工作 | 必须取得的验收证据 |
|---|---|---|
| 0 环境与可行性 | 检查 Windows/Python/CPU/GPU/磁盘，建立独立环境；核实数据 schema、split、license、revision，加载冻结 BiomedCLIP | 环境 JSON、真实样本、512 维文本/图像编码、运行日志 |
| 1 小规模检索 | 32–100 对真实图文；按 ID 缓存、断点续跑、NumPy/可选 FAISS；三种基本检索；中文 Streamlit | 数据 manifest、单位范数特征、三种搜索真实结果、自排除检查、缓存复用测试、UI AppTest、HTTP 健康检查 |
| 2 自主对比学习 | 官方 train/validation/test 独立抽样，泄漏审计；残差图文投影、对称 InfoNCE、温度、in-batch/random/hard negatives；checkpoint/early stopping | 损失与梯度测试；真实训练日志、恢复测试；一致候选库的原始/投影/困难负样本消融；失败和退化如实报告 |
| 3 多模态产品 | 图文归一化加权融合、以文搜文、来源追溯、PCA/UMAP、MMR、证据工作台；NFCorpus 独立接入 | 联合权重端点测试、MMR 逐步选取与冗余分析、交互检查；NFCorpus 真实 qrels 的 nDCG；绝不虚构图文配对 |
| 4 集合感知与交付 | Deep Sets/Attention Pooling 条件排序，概念覆盖/配对弱监督；技术报告和错误分析 | 与 Top-K/MMR 同协议比较；记录弱标签局限；不稳定时保留 MMR 为默认；复现实验和演示说明 |

## 规模与时间建议

- 第 1 周：Phase 0/1；smoke 32–100 对，debug train 500 对。
- 第 2 周：Phase 2；本次按用户要求 train 5,000、validation 1,000、test 全量 9,927；只训练缓存特征上的小头。首次对比已完成，改进需继续依赖 Validation。
- 第 3 周：Phase 3；standard train 5,000–10,000 可配置；NFCorpus 视时间接入。
- 第 4 周：Phase 4；神经集合排序为有条件进阶模块，不以不可复现曲线赶工。

## 统一实验协议

固定种子与样本 manifest，记录候选库和查询 ID。图文配对检索报告双向 Recall@1/5/10 和 MRR；这些指标只衡量原始配对的排名。官方 test 留作最终测试，不能挑选超参。首批 train 演示结果仅是流程 smoke，不是独立测试结论。基于 PMC 的模型预训练与 ROCOv2 可能重叠，不能声称严格未见泛化。来源、重复像素与近重复图注在可得信息内审计；没有论文 ID 时明确无法排除同论文泄漏。
