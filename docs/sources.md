# 来源核实（2026-12-05）

## Phase 2 补充核实

- 在 HF 数据集发布者的公开仓库 https://github.com/sctg-development/ROCOv2-radiology 找到 `source_dataset/license_information.csv`，包含 ID/PMCID/Attribution/Link；因此 Phase 2 已能按论文来源审计。此前“HF 四字段没有论文 ID”的观察仍成立，但不再表示项目无法从其他原始映射获得来源。
- 固定发布者 commit `2142dd43fd7f64b9f36477e3777e2853c73d4526`，下载 captions、concepts_manual、license_information 小型元数据和抽中的逐张 JPEG，不一次性下载整个镜像。原始 URL、CSV SHA、JPEG SHA、PNG SHA、PMCID、原文链接与署名许可均写入新 manifest。
- 抽查原始逐图源与 Phase 1 HF streaming 的前 8 对：图注/CUI 全部一致，尺寸全部一致；6 对 RGB 像素相同，train_000005 和 train_000006 像素平均绝对差分别为 0.060639 和 0.000000815（0–255 尺度）。不能声称两个镜像逐像素完全一致。正式 A/B/C 实验统一使用同一固定原始 JPEG 源，不与旧 32 对 smoke 指标混作同一基准。
- 实读 train CSV=59,962（与论文 59,958 有四条差异）；validation CSV=9,904，其中一条 U+202F 空图注被显式排除；test=9,927。完整记录见 `data/phase2/metadata/provenance.json`。
- 官方 Validation/Test 的论文来源存在重叠，因此在任何训练前按预定规则去污染 Train/Validation；Test 完整保留。具体规则见 phase2_protocol.md。

## 数据

- HF 镜像：https://huggingface.co/datasets/eltorio/ROCOv2-radiology
- 原始发布：https://zenodo.org/records/10821435
- 论文：https://www.nature.com/articles/s41597-024-03496-6
- 已直接读取仓库 README、Hub API 和 viewer 首条真实记录；字段仅 image、image_id、caption、cui，不能从这些字段推断 PMC 论文地址。
- HF README YAML 的数量为 train=59,962、validation=9,904、test=9,927；同一 README 正文写 train=59,958，有四条差异。工程以实际数据 schema 和迭代结果为准，不声称二者完全一致。
- HF 镜像标注 CC-BY-NC-SA-4.0，Zenodo 原始记录标注 CC-BY-NC-4.0；记录各自来源。逐图原文许可和 PMC ID 未在 HF 四字段中给出，不能伪造。以后补充官方映射后才能展示论文级追溯。
- 全量镜像约 18.6 GB，不下载。默认 datasets streaming 读取 train 前 32 对；若 parquet range 请求失败，可显式用同仓库 Dataset Viewer rows API 逐条取样并记录传输方法与 revision。
- Nature 页面在浏览工具中访问失败；不得声称完成全文审查。数据卡引用存在不一致，正式引用优先以论文 DOI 和原始作者信息核验。

## 模型

- https://huggingface.co/microsoft/BiomedCLIP-PubMedBERT_256-vit_base_patch16_224
- 官方示例使用 OpenCLIP、本地 JSON 配置与权重方式；本项目采用该本地配置方式以固定 revision 并支持离线。
- 配置确认：embed_dim=512、vit_base_patch16_224、图像 224、文本模型 microsoft/BiomedNLP-BiomedBERT-base-uncased-abstract、context_length=256、CLS pooling、MLP projection。
- 权重仓库 MIT；模型卡 intended use 是研究和结果复现，部署用例在其 intended use 之外。当前交付为本地课程研究原型，不作为临床系统或公开商业服务。
- PMC-15M 预训练图文可能与 ROCOv2 的 PMC 来源重叠，无法证明完全独立。
- 官方历史示例依赖 OpenCLIP 2.23/transformers 4.35。本项目选择与本机 Python 3.11 可配合的固定版本，必须用真实推理检验兼容性。

## 接口文档

- https://huggingface.co/docs/datasets/stream
- https://github.com/mlfoundations/open_clip/blob/main/src/open_clip/factory.py
- https://pytorch.org/get-started/locally/
