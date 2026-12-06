# 产品库、ROI 与14类概念：验收与使用

在侧栏选择快速演示（32）、标准（1000）或扩展（5000）；标准与扩展来自既有ROCOv2官方Train，seed=42选取标准1000。图像类型筛选是对图注显式词语的保守推断，不是人工类型标注；未提及和存在多个类型的样本标为unknown，不冒称准确标签。筛选后显示实际剩余规模。默认仍为32对、NumPy精确检索。

## 签名与缓存

历史 `indexes/phase2/frozen/train/features.npz` 的5000个ID顺序与Train manifest、manifest摘要一致，float32双塔特征均为[5000,512]、有限且L2归一化。模型revision、tokenizer revision、原始数据revision和模型provenance检查一致；图像预处理/模型配置文件与权重按已有provenance验证。CPU环境 torch2.8/torchvision0.23 与原GPU环境 torch2.9/torchvision0.24 造成runtime签名不同。

以seed=20261206固定抽取32条真实样本，核验图像SHA256并用CPU重算：图像余弦最小0.9999998808，文本余弦最小0.9999998212；最大绝对差分别4.18e-7和3.28e-7。结果仅证明抽样数值一致，不是全部样本逐条重算。本机审计原始结果（本地运行产物，公开包未包含：../outputs/product_library/cpu_cache_audit.json）记录模型及数据revision、权重配置、样本ID、源缓存与manifest SHA、特征格式和依赖版本。源文件不改；产品缓存只写入 `indexes/product_library/<当前签名>/train`，携带原签名、源哈希、审计路径、选择种子和新签名；继续调用原有 `load_bundle` 身份/ID/归一化检查。GPU运行环境使用原缓存同签名独立产品副本。

本机缓存可用；新环境须先按原始数据和模型许可合法准备资源，再运行 `python -m scripts.audit_product_cache` 和 `python -m scripts.build_product_library`。脚本不会覆盖已有产品缓存。权重、索引、数据、私有样本ID和本地环境均不上传源码库。

## 检索与 ROI

三种库均使用真实索引及图注，支持四种原有Frozen全局检索模式；CPU实际检查三库共12项通过，RTX 5060实际跑通5000条文本搜图。标准/扩展库局部MaxSim只处理全局Top候选，用户可选候选数（最多100），不声称全库局部排序或可靠性能提升；候选局部特征分批按需提取并缓存。图像类型过滤属于独立的筛选子集。

“局部区域检索 ROI”选择内置图像，调整原图像素坐标、预览框与裁剪内容；裁剪图像送入未改动的BiomedCLIP预处理及图像编码器，再查询同一全局图像/文本库。全图和ROI结果并列，图像查询排除自身，图注查询保留自身配对。ROI坐标是原图边缘坐标，不借用Patch坐标。模型重新对裁剪图做Resize/CenterCrop，不能把结果理解为预测框或诊断。

实际CPU案例：`ROCOv2_2023_train_000001`，原图682×748，ROI `[170,187,511,561]`；全图与ROI图像Top-1同为 `ROCOv2_2023_train_000031`，其余Top-5有所变化。个例无人工ROI检索相关性真值，不证明检索提升。本机完整结果（本地运行产物，公开包未包含：../outputs/product_library/roi_example.json）。全图ROI与原始图像查询排序一致测试通过；RTX 5060实际ROI图文检索通过。Patch聚合方案没有验证，暂不提供。

## 概念与翻译

`meddeep/translation.py` 的REGISTRY列出14类中英文、别名、提示词、来源与功能：原8类支持区域监督，其余Consolidation、Edema、Emphysema、Fibrosis、Pleural Thickening、Hernia仅供全局搜索。图库不保证存在每类疾病。完全匹配的中文名称先经过固定字典，不调用翻译模型；“未见气胸”等含修饰文本不会误匹配，继续本地OPUS-MT/术语保护并要求人工校对。原始中文、原译、建议和确认译文保留在当前会话。先前56条例子有已知错误并缺独立医学人工审核，详见[质量报告](medical_translation_quality_20261206.md)。

## 初步验证及未完成项

CPU三库四模式、标准库5候选真实局部重排、真实CPU/GPU ROI、CPU/GPU缓存、浏览器切换三库及ROI对比已执行。全库准确率未重新评估，ROI没有相关性标注，56条翻译参考缺医学人员独立审核。最终CPU全套68通过、5项CUDA跳过；RTX 5060环境相关GPU/集成测试26通过。真实浏览器完成三库切换、医学概念应用、图注CT筛选、真实检索和ROI比较；首次概念选择后折叠区收起，修复后复验通过。所有平台资源恢复和真实医学应用效果仍需检查；结果不得当作诊断或新临床能力。

最终交付复核还逐一核验了 5,000 张 Train 图像的文件哈希，缺失或变化为 0；CPU 最终回归为 68 通过、5 跳过。汇总见 [验收记录](evidence/product_enhancement_checks.json)。
