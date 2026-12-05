# Phase 3B：区域监督的医学概念响应

完成日期：2026-12-05。本项目以课程算法展示为目标，完成一个固定方案，没有开启大规模调参、论文式消融或SOTA比较。Phase2/3A历史模型与结果保留。

## 数据、访问与一致性

数据来自[NIH Clinical Center公开目录](https://nihcc.app.box.com/v/ChestXray-NIHCC)，论文为[Wang et al., ChestX-ray8, CVPR 2017](https://arxiv.org/abs/1705.02315)。镜像为[timm/nih-chest-xray-14](https://huggingface.co/datasets/timm/nih-chest-xray-14/tree/c1bf579641b3256b4d49924436984b82bee5834d)，revision固定c1bf579641b3256b4d49924436984b82bee5834d。

官方旧直接下载端点返回403；正常浏览器打开公开共享页面后无需登录即可点击下载，取得BBox_List_2017.csv与FAQ。没有绕过访问控制。FAQ Q04说明可以使用数据，但须提供官方来源、致谢NIH Clinical Center并引用原论文；README与页面已落实。FAQ Q02明确不提供原始放射学报告，所以本任务没有伪造报告。

通过另一公开镜像先取得原格式CSV，随后与官方原件字节级核对，二者均92,416字节、SHA256=`0bbfea9d4c4e9771481b3023b1bc9f0df9dea924453b12986beb29b0c4d0c95b`。官方文件、FAQ文本、公开访问记录、镜像卡和provenance保存在data/phase3b/metadata。timm所有984框与CSV逐项匹配，允许float32转换绝对误差1e-4；Infiltrate明确映射为Infiltration。

实际仅获取880张区域影像，57,588,983字节，726患者、984框、8类。没有下载112,120图或完整Parquet分片。公开filter按CSV图像ID选择记录，再下载对应JPEG；逐图原子落盘，已有文件复用。保存图像ID、patient_id、JPEG SHA、尺寸、原始框、来源split及revision。patient_id与文件名前缀核对一致，全部图像实际为1024×1024。镜像是quality95的灰度JPEG重编码，不冒称NIH原始PNG的无损副本；采集尺寸original_width/height不用于1024图上的框坐标。

框格式是1024坐标xywh，左上角(x,y)。八类原框数：肺不张180、心脏增大146、胸腔积液153、浸润123、肿块85、结节79、肺炎120、气胸98。没有把14类所有图像标签当作区域真值。

## 自定义患者级协议

**这些880张图全部原属NIH官方分类test。** 为用于区域监督，先重新建立独立患者级定位划分；本实验不是原官方分类/弱监督协议，不宣称与遵循原协议的论文公平可比。

seed42，固定稀有类别患者优先的贪心分层：仅按类别元数据与容量缺额分配，不看模型/测试分数。每患者全部图像同split，患者、图像ID和跨split图像SHA无交叉，所有类别都保留。

| 自定义划分 | 患者 | 图像 | 图像—概念监督对 |
|---|---:|---:|---:|
| Train | 508 | 609 | 680 |
| Validation | 109 | 130 | 149 |
| Test | 109 | 141 | 155 |

清单及样本digest在data/phase3b/splits.json，拒绝覆盖已有划分。编码器完全冻结，所以可事先提取全部影像特征；训练加载器在读取特征前即过滤掉Test，只用Train更新、Validation选模。Test在best checkpoint与评价协议锁定后一次运行，评价脚本对既有结果仅返回原文件，不换模型反复测试。产品之后查看案例不改变模型或正式评价。

八条固定英文提示：Pulmonary atelectasis、Cardiomegaly、Pleural effusion、Pulmonary infiltration、Pulmonary mass、Pulmonary nodule、Pneumonia、Pneumothorax。它们是类别提示，不是医生短语或报告，不支持可靠任意短语/开放词汇定位。

## 算法和监督

BiomedCLIP保持冻结，读取Text Transformer原始768维有效Token隐藏态，以及ViT去CLS后的196×768 postnorm隐藏态。保留未经区域训练的预训练512维Token/Patch投影作为对照。独立新建Text与Patch两个 `LayerNorm(768) → Linear(768,256) → GELU → Dropout(.1) → Linear(256,128)`，合计462,592可训练参数，不复用Phase2残差头。

两侧投影后L2归一化，计算A_ij=cos(q_i,p_j)；mask有效Token均值得到s_j，再用P=softmax(s/.07)生成空间分布。基线也对有效Token的预训练512维相似度求均值，空间温度同为.07；这是Phase3A整体文本条件响应，不把全局检索得分冒充定位分数。

对同类别多个框采用连续矩形并集，用实际Resize/CenterCrop映射到224坐标。c_j为并集与第j个16×16 Patch的重叠面积/256，Y_j=c_j/Σc。最小化空间软标签CE=-ΣY_j logP_j。重叠框不会重复计数；完全裁剪不可见的监督拒绝。NIH当前均方图，但非方图裁剪/逆映射也由单元测试覆盖。

框内包含正常组织，框外也可能有其他异常，空间归一化监督不能解释为逐像素病变/正常标签。只训练有框的图像—概念对，不使用其他疾病或未标注图像作为确定负样本。没有生成伪框或假病历。

## 实际训练

RTX5060 8GB提取880图冻结特征约50.65秒；图像缓存float16，训练float32。先32训练/16验证对运行2轮smoke，单独保存，不混入正式报告。

正式batch32、AdamW lr.001/weight decay.01、cosine scheduler最长40轮、梯度范数裁剪1、固定seed42，Validation空间CE选最佳，min_delta=.0001、patience8。实际训练11轮，最佳第3轮，验证CE=4.0810636，Validation Pointing55.70%；第4轮后验证CE回升，保留过拟合记录。训练调用12.75秒，包含缓存读取，不包括首次冻结编码。轻量头每轮仅约22个minibatch，所以无需长时间大模型训练。

best/last checkpoint包含模型、optimizer、scheduler、epoch、早停、shuffle/CPU/CUDA RNG与数据/基础模型契约，可--resume恢复。配置与权重位于configs/phase3b.json与checkpoints/phase3b/alignment，smoke独立目录。没有因Test结果再改配置。

![真实训练曲线](assets/training_curve.png)

## 独立定位评价

Pointing：峰值Patch中心逆映射原图后落入任一同类别真值框。Mass：ΣP_j c_j，是分布落入框并集的质量。Top20区域覆盖：最高40/196格覆盖的框并集面积/总框面积。后二者不是BBox IoU；没有预测边界框，因此不报告BBox IoU。所有数值为图像—概念查询平均，多个概念可来自同图，并非155位独立患者。

| 方法/划分 | Pointing | 框内响应质量 | Top20区域覆盖 |
|---|---:|---:|---:|
| 原局部响应 / Validation149 | 2.68% | 3.94% | 10.42% |
| 区域监督 / Validation149 | 55.70% | 30.77% | 82.46% |
| 原局部响应 / Test155 | 2.58% | 4.59% | 10.87% |
| 区域监督 / Test155 | 54.19% | 33.67% | 82.72% |

Test固定中心点Pointing20%。Test真值区域平均占图像7.66%，均匀空间分布的框内质量也是7.66%；监督模型质量33.67%，比均匀多26.01个百分点。该结果支持在本小型自定义基准上有区域响应增量，不证明临床可靠或超越SOTA。正式结果及每查询数值见outputs/phase3b/evaluation.json，响应数组在test_responses.npz。

| Test概念 | 样本数 | 原局部Pointing | 监督Pointing |
|---|---:|---:|---:|
| Atelectasis | 33 | 0% | 27.27% |
| Cardiomegaly | 22 | 4.55% | 100% |
| Effusion | 23 | 8.70% | 60.87% |
| Infiltration | 19 | 0% | 68.42% |
| Mass | 13 | 0% | 38.46% |
| Nodule | 12 | 0% | 25% |
| Pneumonia | 18 | 5.56% | 72.22% |
| Pneumothorax | 15 | 0% | 33.33% |

大框/固定解剖位置更容易；心脏增大22例全中不意味着100%临床定位准确率。小病灶14×14分辨率不足，肺不张/气胸响应有偏差；潜在解剖位置先验与真正概念特异性贡献没有被充分分离。还没有多中心外部验证、像素级病变监督或开放词汇评估。无论文式置信性/SOTA主张。

## 真实成功与失败

按既定Test顺序分别取前三个原失败→监督成功、监督失败，以及原成功→监督失败；实际得到3改善/3失败/1退化，全部保留。图中绿框均为人工标注，绝非模型预测框；热图余弦固定[-1,1]并映射原图，颜色不视为跨模型置信度。

![改善：心脏增大](assets/improved_0_00000398_003_Cardiomegaly.png)

![失败：肺不张](assets/failed_0_00000147_001_Atelectasis.png)

完整索引在outputs/phase3b/cases/index.json，含矩阵和Token。成功只按当前指标定义；不能仅凭图像观感宣称医学正确。

## 产品、测试和复现

新增第六页“医学概念定位”，原五页保留；真实内置NIH图像、八类提示、原图/基线/监督响应、标注框、Token/矩阵与透明度，随时返回原检索。未标注类别明确不判断阴性，单类别独立Test结果显示在界面。Global默认不变。

CPU单元38通过/2CUDA跳过，真实集成10通过/2CUDA跳过；GPU区域数学与真实模型/页面8通过。旧全局排序与Phase2模型切换回归通过，旧缓存和四个Phase2 checkpoint哈希与Phase3A.5记录一致。真实Chrome区域页/Token/矩阵/返回Global通过。XML、CPU/GPU数值与截图在outputs/phase3b。

```powershell
# 只在尚无数据时准备；官方公开页面下载需浏览器测试依赖
.\.venv\Scripts\python.exe -m scripts.download_nih_metadata
.\.venv\Scripts\python.exe -m scripts.inspect_nih_box_browser
.\.venv\Scripts\python.exe -m scripts.prepare_nih_regions
.\.venv\Scripts\python.exe -m scripts.split_nih_regions
.\.venv-gpu\Scripts\python.exe -m scripts.cache_nih_regions --device cuda
.\.venv-gpu\Scripts\python.exe -m scripts.train_nih_alignment --device cuda --smoke
.\.venv-gpu\Scripts\python.exe -m scripts.train_nih_alignment --device cuda
# 已有checkpoint时使用--resume，不覆盖既有结果
.\.venv-gpu\Scripts\python.exe -m scripts.evaluate_nih_alignment
.\.venv-gpu\Scripts\python.exe -m scripts.export_nih_alignment
.\.venv\Scripts\python.exe -m streamlit run workbench.py
```

已有划分拒绝覆盖，已有训练拒绝无resume覆盖，已有最终评价只读取原结果。正式验收不需要重训。MS-CXR/CheXlocalize访问手续仍未完成，本阶段没有绕过或继续寻找其他数据方向。当前核心AI任务到此完成，不自动扩展新模型。
