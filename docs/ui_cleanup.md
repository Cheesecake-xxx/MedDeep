# 当前界面：融合画布、模块帮助与输入框修正

本轮按用户连续反馈修正界面，保留玫红整体方向，不将全站改为粉色。模型、检索、数据划分与历史指标不变。

![实际融合式首页](assets/pink/15_integrated_canvas.png)

## 已调整

- **主视觉**：原先将手与人形放在深色图片卡中，框感明显。当前使用真实透明PNG作为装饰层，把手、发光人形和扫描环直接叠在首页整片渐变画布上；标题和内容卡片处在其上方。该图是AI装饰插画，不是医学影像或模型输出。
- **说明整合**：首页25个额外帮助图标减少为9个模块标题旁图标，悬空问号行归零。按钮只在悬停时解释，不再加独立问号。重要参数保留原生help；详细解释按当前页面整合到侧栏“使用指南”，原67个双语主题保留。
- **卡片对齐**：专业探索和演示卡统一标题层级、间距与按钮底边；演示标题简化。标题与问号同一行，避免额外帮助行撑开卡片。
- **输入框**：只修正`.st-key-search_text`中的英文医学文本框，浅粉底`#FFF2F7`配深色文字`#44303D`；覆盖BaseWeb内层继承的深底色。侧栏、玫红主按钮及其余全站色系保留。
- **帮助可读性**：侧栏使用指南正文沿用深底浅字，中英切换同步。无需上传文件；原始模型输出、英文查询、Token和科学色阶保持。

页面仍由Streamlit承载既有Python模型和交互，但构图改为自定义的页面级背景与透明装饰叠层，不再受限于“把主视觉放进一张卡片”的做法。没有增加运行依赖，也没有迁移或重写AI后端。

## 运行及验收

```powershell
.\start.ps1 -Port 8503
```

CPU完整套件59通过/5项CUDA跳过；最终帮助/主题专项4通过；融合首页、发布与语言专项7通过。浏览器实际检查由`scripts/check_ui_cleanup.py`执行，核验中文/英文、1366px笔记本、模块问号及使用指南、按钮底边、指定输入框计算样式、真实检索与全部七页。

最终Chrome检查11项通过：中文/英文及1366px尺寸按钮对齐误差小于2px、主页9个说明/0悬空行、透明主视觉、单输入框颜色、使用指南、真实检索及七页导航。汇总见[验收记录](evidence/ui_cleanup_checks.json)。英文长标题曾受继承内边距影响，现已清除标题默认padding、固定标题区高度并精简重复的按钮文字，修正后复验通过。

109项历史保护文件SHA256保持一致。前一版密集问号/独立主视觉框截图和实验记录保留；本轮没有新增训练、调参或医学评价。

## 新装饰资源

资源：[14_medical_glow_cutout.png](assets/pink/14_medical_glow_cutout.png)。使用内置`image_gen.imagegen`生成，透明PNG已复制到项目并保留原文件。代码仅将其作为首页CSS背景装饰，不送入模型、数据缓存、训练或评价。

最终生成提示词：

```text
Use case: stylized-concept. Create a premium decorative cutout artwork for a rose-pink medical AI dashboard, on a genuinely transparent background. Original composition: a realistic elegant doctor's right hand, palm facing upward, entering from the lower right edge with a clean white coat sleeve. Floating just above the palm is a small luminous soft white human silhouette, simplified smooth human form, no face, no visible anatomical organs, glowing white medical plus symbol centered on its chest. Surround the floating person with delicate concentric white/pale pink holographic rings, several very subtle sparkle dots and tiny medical glyphs. The human is about half the total artwork height, positioned over the center of the hand. Beautiful soft pink-white bloom, translucent light edges designed to blend seamlessly into a dusty rose gradient webpage. Hand carefully anatomically natural, premium medical technology advertising photograph mixed with restrained CGI hologram. Landscape composition, subject entirely contained except sleeve at right edge. Fine, graceful, sophisticated, airy. No rectangular background panel, no opaque backdrop, no card, no text, no UI, no data, no logos, no diagnosis or heatmap. Keep glow subtle, avoid strong saturated magenta and dark shadows. This is decorative brand art, not a medical image or an AI diagnostic result.
```
