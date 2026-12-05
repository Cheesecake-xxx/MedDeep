# 第三方项目、模型与数据说明

核查日期：2026-12-05。公开交付包只分发项目源码、文档、紧凑实验摘要及经筛选的展示图，不捆绑下面的软件二进制、完整模型或数据集。安装依赖和获取资源时须保留上游许可。本文件是来源记录，不替代原许可证。

| 项目 | 核查的许可/条款 | 来源 |
|---|---|---|
| PyTorch / torchvision | BSD风格许可；随包第三方组件另有说明 | [PyTorch LICENSE](https://github.com/pytorch/pytorch/blob/main/LICENSE) |
| OpenCLIP | MIT | [LICENSE](https://github.com/mlfoundations/open_clip/blob/main/LICENSE) |
| timm | Apache-2.0 | [仓库](https://github.com/huggingface/pytorch-image-models) |
| Transformers / Hugging Face Datasets | Apache-2.0 | [Transformers](https://github.com/huggingface/transformers)、[Datasets](https://github.com/huggingface/datasets) |
| Streamlit | Apache-2.0 | [LICENSE](https://github.com/streamlit/streamlit/blob/develop/LICENSE) |
| NumPy / SciPy / pandas | BSD风格许可；wheel内附属组件按随包说明 | [NumPy](https://numpy.org/doc/stable/license.html)、[SciPy](https://github.com/scipy/scipy/blob/main/LICENSE.txt)、[pandas](https://github.com/pandas-dev/pandas/blob/main/LICENSE) |
| Pillow | MIT-CMU | [许可](https://pillow.readthedocs.io/en/stable/about.html#license) |
| pycocotools / COCO API | FreeBSD/BSD-2-Clause风格 | [官方license](https://github.com/cocodataset/cocoapi/blob/master/license.txt) |
| Matplotlib | Matplotlib/PSF风格 | [许可](https://matplotlib.org/stable/project/license.html) |
| Playwright | Apache-2.0；仅开发验收依赖 | [仓库](https://github.com/microsoft/playwright) |

## BiomedCLIP

[官方模型卡](https://huggingface.co/microsoft/BiomedCLIP-PubMedBERT_256-vit_base_patch16_224)标注MIT，预训练权重由微软提供，本项目没有提出或从头训练新的基础模型。固定revision见configs/smoke.yaml与docs/evidence/weights_manifest.json。模型卡注明预期用途为研究/结果复现，其他部署不在其已说明的预期用途中；这不是把MIT许可证改写成另一种许可证。本项目交付为本地教学研究软件，不是临床服务。公开包不重分发约748MiB基础权重。

## ROCOv2

[HF镜像](https://huggingface.co/datasets/eltorio/ROCOv2-radiology)标注CC-BY-NC-SA-4.0；[Zenodo原发布](https://zenodo.org/records/10821435)历史核验记录为CC-BY-NC-4.0；逐图还应参考原文许可与署名映射，不能把模型MIT许可套给医学影像。来源版本与差异见docs/sources.md。为避免混合许可再分发，公开包不包含ROCO图像、整库图注、特征、ROCO图像的界面截图或Phase2权重。全部原件与失败实验在本地保留；需要时按来源许可自行获取。

## NIH ChestX-ray14

[官方公开来源](https://nihcc.app.box.com/v/ChestXray-NIHCC)的FAQ Q04允许使用，并要求链接官方来源、致谢NIH Clinical Center和引用[Wang等CVPR2017论文](https://arxiv.org/abs/1705.02315)。已通过官方正常下载按钮取得并核验FAQ/原始CSV，文件哈希见docs/evidence/source_hashes.json。影像使用[timm固定revision镜像](https://huggingface.co/datasets/timm/nih-chest-xray-14/tree/c1bf579641b3256b4d49924436984b82bee5834d)的JPEG重编码，仅下载880张框影像；并非原PNG无损副本。

docs/assets中NIH案例及相关截图是本项目真实模型输出的可视化衍生图，感谢NIH Clinical Center。原始影像与医生框属于该数据来源，热图与叠加由本项目生成；绿框不是模型预测框。公开包不带完整影像或患者清单。患者号仅为数据集去标识化ID，不是公开诊断服务。

MS-CXR/CheXlocalize受各自访问条款限制，未取得完整授权数据，未下载或打包；不能将公开接口代码说成已经获权的数据。

## 自主实现的边界

残差MLP、InfoNCE、困难负例过滤、MaxSim、框面积软标签和训练循环由本项目实现，但均建立在已有研究方法上，不声称发明这些基础算法。代码不包含复制整套上游模型源码；对应论文与项目引用见README和docs/interview_guide.md。自主权重与上游预训练权重分开保存，公开包默认不分发任何权重。

## OPUS-MT 中文翻译模型

Helsinki-NLP/opus-mt-zh-en，Helsinki-NLP，模型卡： https://huggingface.co/Helsinki-NLP/opus-mt-zh-en ，许可 [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/)；模型基于 OPUS-MT（Tiedemann and Thottingal, EAMT 2020）。模型权重由用户单独下载，不随本源码发布。
