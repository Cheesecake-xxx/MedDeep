# Rose Medical Dashboard：参考图风格试版

这是按用户提供的医疗仪表盘参考图制作的实际Streamlit界面试版。沿用MedDeep品牌和真实功能，借鉴深玫瑰侧栏、柔粉画布、大幅主视觉、白色圆角卡片与暖橙按钮；没有复制参考图的患者名单、营收、增长率、头像或CRM功能。

![实际桌面试版](assets/pink/13_rose_dashboard_preview.png)

首页右侧展示4种实际检索任务、配置中的医学概念数量、当前导航页面数量及真实会话推理设备。文字/图片/联合检索、NIH区域响应、中英切换和67组问号说明保留。其他六页共用新的背景、侧栏、卡片和控件样式，模型与科学图像不改。

## 实际运行与检查

```powershell
.\start.ps1 -Port 8503
# CUDA
.\start.ps1 -Device cuda -Port 8503
```

CPU完整套件59通过/5项CUDA跳过；GPU设备切换、CPU/GPU区域响应、英文CUDA检索及主题检查共5通过。Chrome9项检查涵盖七页、中文1600×1150、1366×900笔记本、英文布局、导航白字、真实检索、NIH三图和矩阵问号。保存9张真实截图在本地`outputs/rose_preview/screenshots/`。109项历史模型、算法、划分与结果文件SHA256保持一致。见[验收记录](evidence/rose_preview_checks.json)。

初张截图发现深侧栏未选中导航继承了深色文字，已改为白字并在浏览器检查所有实际颜色；深色渐变底部、柔粉画布上的说明文字以及橙色按钮也校验了对比度。页面没有添加新的依赖、训练或评价结果。

试版前的主题配置、Streamlit配置、前端入口、产品组件、CSS组件和翻译目录保存在本地`outputs/rose_preview/before/`，方便继续调整或恢复。历史截图、模型和实验全部保留。

## 主视觉来源与生成记录

- 使用技能：imagegen；执行方式：内置`image_gen.imagegen`，未调用CLI或收费API客户端。
- 资源：[12_rose_hero.png](assets/pink/12_rose_hero.png)，已复制到当前项目。原生成文件保留，不覆盖旧素材。
- 用途：CSS背景装饰；页面明确标注“AI生成的装饰插画 · 非医学影像或模型响应”。图像没有进入数据集、特征提取、训练或评价，不代表模型医疗能力。
- 科学影像/热图/相似度矩阵继续使用原数据和色阶。

最终生成提示词如下（原文）：

```text
Use case: stylized-concept. Asset type: wide decorative hero artwork for MedDeep, a medical AI research desktop application. Create an original premium photorealistic editorial 3D composition, panoramic landscape 1536x1024 or wider. Deep dusty rose and mauve background fading smoothly to blush pink. On the right half a realistic doctor's open palm with a white sleeve gently supports a small luminous translucent holographic human silhouette, elegant circular fine-line scanner rings and sparse subtle light points. Warm white and very pale pink light, refined professional healthcare technology, serene, cinematic soft lighting, muted colors. Leave the entire left 45 percent clean and dark muted rose for white headline overlay implemented in code. The hand should be in the lower right, torso hologram above it, fully inside frame. No text, no typography, no interface, no statistics, no logos, no charts, no actual radiograph or medical scan, no disease localization or bounding boxes. This is clearly an illustrative brand visual, not medical evidence. Avoid cartoon, oversaturated magenta, busy HUD graphics, garish neon, extra hands, excess fingers. Save resulting asset as a normal generated image for project use.
```
