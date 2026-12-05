# Phase 2 正式协议

## 数据来源与抽样

原始配置为 `configs/phase2.yaml`。保留 `data/rocov2` 和 `indexes/base` 的 Phase 1 数据，不将 32 对演示库作为正式训练与测试基准。

HF parquet 支持按列 streaming，已实际验证 `image_id/caption/cui` 三列读取。为避免对随机图像取样时读取覆盖全 train 的大块 parquet，正式准备采用该 HF 数据集发布者公开的 `source_dataset`：固定 Git commit，先读取 captions、concepts_manual 和 license_information 小型 CSV，再只下载抽中图像。这是同一个 ROCOv2 的原始发布者数据及相同图文 ID，未替换数据集或模型。记录逐图 URL、源 JPEG SHA256、规范化 PNG SHA256、CSV SHA256 和 commit。逐图 JPEG 下载使用有界线程池、逐记录缓存及重试，完整数据集不会一次性下载。

发布者 commit：`2142dd43fd7f64b9f36477e3777e2853c73d4526`。HF 对照 revision：`80ffeef4eb8d34d27cb5c2815305f1d8aee8a83c`。

实际 CSV 有 59,962 条 train，与论文所列 59,958 差四条，保留实读计数，不擅自猜测要删哪四条。Validation CSV 有 9,904 行，其中 `ROCOv2_2023_valid_003902` 图注仅含空白字符 U+202F，排除并记录原行后有 9,903 条有效图注；Test 实读 9,927 条。CUI 缺失时必须显式空列表和标记，不能编造概念。

## 预先固定的去污染规则

1. Test 保留官方全部 9,927，不按模型表现或重复程度筛改测试集。
2. Validation 排除与任意官方 Test 同 PMCID 或规范化图注相同的记录，并在同 split 按规范化图注去重，再用种子 43 无放回均匀抽 1,000。
3. Train 排除与任意官方 Validation/Test 同 PMCID 或精确规范化图注相同的记录，并在 Train 按图注去重，再用种子 44 抽 5,000。根种子为 42。
4. 选择记录与顺序保存于 `data/phase2/selection.json`；续跑不能改变选择。Test 按原始 ID 顺序。
5. 全部已选择图像下载后审计跨 split 的 ID、PNG SHA256、图注和 PMCID。精确泄漏或高相似图注未处理时训练门禁失败，必须在训练前处理并重新冻结训练/验证 manifest。测试数据不进入训练、负例挖掘、模型选择或超参数搜索。
6. 字符 trigram TF-IDF 近邻且图注序列比 >=0.90 的跨 split 候选，在训练前保守排除 Train/Validation 对应记录，用固定替换种子补足规模。初次发现 8 对，替换 Train 5 条、Validation 3 条，种子分别为 143 / 142。旧清单、排除理由、替换清单与临时基准全部归档；最终测试集不变。
7. 平均哈希相同的图像进一步检查 64×64 灰度 MAE≤1、95% 像素差≤3、宽高比差≤2%、排除近乎纯色图；只有高度近似的匹配才阻止训练。弱平均哈希碰撞仍留作审计候选。它们不是重复的完整真值；近邻检索不是语义等价的穷尽检验。

只在训练前使用 Test 的来源元数据/图像哈希进行泄漏审计，不利用 Test 检索分数或模型误差进行筛选。Validation 候选总体经过去污染，结果不能直接与未去污染的公开结果比较。PMC-15M 预训练重叠仍未知。

## 冻结基准和训练

原始 BiomedCLIP 参数完全冻结，先保存完整 Validation 1,000-query / 1,000-candidate 双向配对基准。只有审计通过且基准签名对齐，训练 CLI 才允许运行。

两路独立残差头：`512 → 256 → 512`，GELU、dropout=0.1，最后 Linear 权重及偏置初始化为零，输出 L2 归一化。输入是缓存特征。两个模型分别从相同恒等初始化和相同随机种子训练：B 只用 masked symmetric InfoNCE；C 加入 train-only 困难负例辅助项，不从 B checkpoint 接着训练，以避免将训练时长混为算法收益。

AdamW，初始 lr=1e-4，weight_decay=0.01，temperature 从 0.05 开始学习（温度参数不做 weight decay），batch_size=64，最多 30 epoch，CosineAnnealingLR，早停 patience=5。按 Validation 全库双向 Recall@1 平均值选最优，若相同按 MRR 平均值。未使用测试分数调参。

训练分母是 batch；validation loss 分母是整个 1,000 库，二者的数值范围不同。训练对比准确率不等于检索 Recall，所有报告 Recall 均通过完整对应库计算。

## 负例过滤

排除正确配对、相同图像哈希、相同规范化图注、同 PMCID 的负例；对高冻结文本余弦（>=0.90）且概念高度重合（Jaccard >=0.8）或近重复图注（序列比 >=0.90）的候选，标为疑似正例并从负例分母中排除。CUI 可能仅表示影像模态，过滤是保守的弱规则，不代表医学相关性真值。

困难负例只用 Train 的冻结特征，以文本→图像和图像→文本两个方向各取前 4 个可用负例，保存每个 ID、分数、过滤规则和训练 manifest 签名。辅助损失是正例 + 显式困难负例分类，两方向平均，乘 0.2 加到基本 InfoNCE。在当前 batch 内已经出现的困难负例不再在辅助项中强化。没有有效显式负例时该行辅助损失为零。

## Checkpoint、测试锁定与部署

每个 epoch 保存真实 loss、lr、温度、全库 Validation 指标和耗时。checkpoint 包含模型、温度、optimizer、scheduler、epoch、历史、早停状态、CPU/CUDA RNG、shuffle Generator 和 Python RNG。恢复时检查训练/验证 manifest、冻结模型、完整设置及 seed，禁止混合实验。

B/C 完成 Validation 后先生成 `final_protocol.json`，固定所有超参数、最佳 checkpoint SHA256、候选库规模和 UI 模型选择。之后才能执行 Test 评价。Test 报告包括所有查询的 rank、失败查询的前十候选、Recall@1/5/10、MRR、Median Rank 和耗时。不能只保留有提升的方向。

CPU `.venv` 和 GPU `.venv-gpu` 分离。后者复用已有 torch 2.9.1+cu128 / torchvision 0.24.1+cu128，未修改原 conda 环境。GPU 与 CPU 缓存运行时签名不同；投影复用必须核验完全相同的基础权重与模型配置，并为每个来源特征签名、manifest、checkpoint SHA、投影设备单独保存派生索引。原始特征永不覆盖。

交互工作台的原始/训练模型比较使用相同的 32 对演示库，不与正式 1,000/9,927 候选库分数混淆。图文联合检索为投影空间内归一化加权融合；不宣称实现组合逻辑推理。
