# Phase 3B 区域数据准入与接口准备

## 最新：NIH公开区域数据已获取并验收

2026-12-05按用户新授权改用NIH ChestX-ray14框子集。880图/984框/726患者已真实读取，仅下载57.6MB JPEG影像。官方Box正常浏览器下载CSV与FAQ；镜像CSV与官方CSV字节级SHA一致，timm镜像全部框逐项匹配，revision固定为c1bf579641b3256b4d49924436984b82bee5834d。FAQ Q04允许使用并要求官方来源链接、NIH致谢、原论文引用，均已落实。不存在认证或DUA绕过。

NIH official test中的区域样本被重新划为自定义患者级Train/Validation/Test：508/109/109患者，609/130/141图，680/149/155图像—概念监督对。框为1024图上的xywh；采集时original_width/height不参与框缩放。图像是镜像JPEG，不冒充原PNG。真实训练与独立评价已完成，完整来源、流程与结果见 [Phase3B实验](phase3b_experiments.md)。

以下MS-CXR/CheXlocalize部分为Phase3A.5时的准备记录，访问限制仍成立；“没有完整区域数据”指当时状态，现已通过NIH路线完成本阶段，没有下载这两个受限数据集。

历史核查日期：2026-12-05（Phase3A.5）。当时没有经核验的完整区域数据；以下接口说明不代表已取得MS-CXR/CheXlocalize访问授权。

## MS-CXR 1.1.0

[PhysioNet官方页面](https://physionet.org/content/ms-cxr/1.1.0/)要求认证用户、规定CITI培训与项目DUA；影像本身需另外满足MIMIC-CXR或MIMIC-CXR-JPG访问要求。用户需要在官方账号下完成认证、提交培训记录、签署并获得相应访问权，再按许可把文件放入本地受控数据目录；不要在聊天或代码中提交凭据。本轮没有登录、签署、下载受限文件或绕过权限。

官方说明提供COCO JSON与CSV及推荐划分，网页示例可确认images/categories/annotations容器与标注split。公开示例不充分披露真实自由短语字段和完整CSV表头，故不硬编码猜测字段；CSV适配尚未实现。收到合法文件后必须核验其版本/哈希/表头和短语字段，不能把目前工程样例当作私有文件验收。

准备接口 `meddeep/data/regions.py::parse_mscxr_coco(path, phrase_field, patient_ids)`：

- 使用COCO的image/annotation/category ID、image width/height/file_name、bbox xywh及annotation split；重复ID、未知类别、无短语、非法split、越界/零面积/非有限框拒绝。
- `phrase_field`必须由真实文件核验后显式指定；不默认猜测text、caption或phrase。
- 图像到患者映射必须由合法MIMIC元数据核对后传入，支持image ID字符串或文件stem键；缺失拒绝。不用图像ID冒充患者ID，不从ROCO构造区域监督。
- `patient_split_check`对所有split合并检查：同一患者不得出现在多个split，同一图像不得映射到不同患者或split。正常同图多标注允许。

接口的COCO工程测试通过；真实MS-CXR私有文件及图像路径匹配、MIMIC患者映射尚未验收。即使标注已获权，也不能在缺影像授权时绕行获取影像。

## CheXlocalize

[Stanford官方入口](https://aimi.stanford.edu/datasets/chexlocalize)目前指向[Redivis数据门户](https://stanford.redivis.com/datasets/efx9-5nspnbb4b)。[官方仓库](https://github.com/rajpurkarlab/cheXlocalize)旧流程涉及AIMI账号、登记和条款；新门户动态权限未完全可读，不能声称可匿名获取完整数据。用户应从当前官方入口完成账号/申请/协议要求，并核对影像是否需要单独CheXpert授权。代码MIT许可不等于影像和标注许可，访问成功后需保存实际条款与版本。

标注是医生疾病类别分割及代表点，不能声称提供MS-CXR式自由短语框。未来若使用，应以官方疾病类别构造提示；分割优先mask指标，若由mask派生框必须明确说明。保留原始类别字符串（例如代码中的Airspace Opacity），不把网站展示名与文件类别静默混同。

已依据公开官方代码核对并准备：

| 官方实际格式 | 接口 | 校验/限制 |
|---|---|---|
| 原始JSON：image_id → img_size:[H,W]，各病类→多个polygon，每点[x,y] | `chex_raw_polygons` | 维度顺序、正尺寸、至少3点、有限坐标、边界；使用PIL，与官方转换一致 |
| 分割JSON：image_id → disease → COCO RLE{size:[H,W],counts:string} | `chex_rle` | pycocotools按Fortran COCO约定解码；保留原始分辨率，校验二值与形状；也支持非压缩列表 |
| 图像名 patient数字_study数字_view数字_frontal/lateral | `chex_patient_records` | 按公开样式提取患者前缀；未知命名拒绝猜测，返回记录可合并做患者级split检查 |

格式证据：[多边形转换脚本](https://github.com/rajpurkarlab/cheXlocalize/blob/master/annotation_to_segmentation.py)、[RLE编码函数](https://github.com/rajpurkarlab/cheXlocalize/blob/master/utils.py)、[官方评价脚本](https://github.com/rajpurkarlab/cheXlocalize/blob/master/eval.py)。公开代码核对不等于已取得完整数据。代表点格式可从官方评价代码核查，但本阶段没有新增代表点评价器。

原始来源为CheXpert validation/test，不能把其test偷偷当训练。未来如建立训练方案，需要先确认许可/用途，明确从非测试患者如何再划训练/验证，保存患者清单和独立测试；这不是本阶段已经完成的工作。

## 预处理与患者级验收门禁

`box_to_crop`使用实际Resize短边224、整数长边和CenterCrop偏移，将COCO xywh变换为224坐标xyxy，裁剪并返回可见比例；丢失区域不捏造监督。`mask_to_crop`最近邻缩放并裁剪，保持二值。响应图逆映射复用Phase3A像素中心坐标规则，框使用边缘坐标规则。测试覆盖非方图、完全裁剪不可见、宽高方向与RLE往返。

授权数据到位后仍必须完成：记录许可/revision/原文件SHA；真实schema校验；图像解码尺寸与标注尺寸一致；患者映射完整；所有split合并的患者/图像无交叉；官方split清单固化；可见区域比例审计和人工坐标抽查。未通过不得进入局部训练或报告pointing/IoU等指标。当前仅合成格式/工程不变量测试通过，没有任何虚构标注、训练曲线或定位分数。
