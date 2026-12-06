# 本地翻译准备

2026-12-06 已新增术语保护建议与机器原译对照，但分段翻译仍有严重错误，且56条例子的医学参考尚未经独立人工核对。当前详细结果与失败记录见[医学翻译质量检查](medical_translation_quality_20261206.md)。

CPU项目环境使用Transformers 4.48.3；依赖隔离安装：

```powershell
.\.venv\Scripts\python.exe -m pip install --target .local/translation_deps --no-deps sentencepiece==0.2.0 sacremoses==0.1.1
.\.venv\Scripts\python.exe -m scripts.download_translation
```

下载后翻译使用本地文件，`local_files_only=True`；不调用在线推理API。翻译采用CPU，不更改BiomedCLIP设备。用户须核对否定、左右侧、程度、医学缩写与疾病概念；规则警告不是医学语义保证，不能证明中英检索等价。模型缺失时仅对八类概念的精确中文名称提供固定提示，不处理带否定或其他修饰的自由文本。

已运行少量真实例子与演示库检索对照；这些例子不能代表医学翻译总体质量。


## 本机真实翻译与检索抽查

下表为32对ROCO演示库文本搜图Top-5结果与人工英文参考查询的交集数；不是正式测试集指标。译文为原样输出，不代表正确翻译。

| 中文 | 本地模型译文 | 术语检查 | Top-5交集 |
|---|---|---|---:|
| 左侧无胸腔积液。 | No chest cavity on the left. | 可能遗漏医学概念：胸腔积液。 | 4/5 |
| 右肺下叶轻度肺炎。 | Light pneumonia in the lower right lung. | 可能遗漏轻度，请核对。 | 4/5 |
| 胸片显示心脏增大。 | Chests show an increase in the heart. | 可能遗漏医学概念：心脏增大。 | 3/5 |
| 双肺未见气胸。 | The lungs have no air chests. | 可能遗漏医学概念：气胸。 | 4/5 |
| CT显示左肺结节。 | CT shows left lung pulmonary knots. | 可能遗漏医学概念：肺结节。 | 3/5 |
| No evidence of 气胸。 | No anger of chest. | 可能遗漏医学概念：气胸。 | 2/5 |
| 未见明显肺浸润，心影增大伴右侧胸腔积液。 | No visible pulmonary immersion was observed, with an increase in the heart shadow accompanied by the right-hand chest cavity concentrate. | 可能遗漏医学概念：心脏增大。; 可能遗漏医学概念：胸腔积液。; 可能遗漏医学概念：肺浸润。 | 3/5 |

部分译文存在明显错误（例如气胸、肺结节和胸腔积液），必须人工修改；规则未覆盖所有错误，也不能保证检测语义反转。
