# 目录、入口与保留策略

唯一推荐产品入口是 `workbench.py`，通过 `start.cmd` / `start_gpu.cmd` / `start.ps1` 启动。`app.py` 与 `local_app.py` 是仍通过回归的历史兼容入口，不属于无效文件；为保留历史功能不删除，也不作为首次使用入口推荐。

| 目录/文件 | 职责 |
|---|---|
| meddeep/product.py | 最终产品样式、首页、演示导航 |
| meddeep/workspace.py | 复用全局与局部服务，模型共享、查询缓存 |
| meddeep/models | 官方双塔、独立全局残差头、Token/Patch缓存 |
| meddeep/retrieval | NumPy/可选FAISS索引、全局查询、MaxSim和候选重排 |
| meddeep/losses、training | Phase2 InfoNCE、训练、困难负例和断点恢复 |
| meddeep/grounding*.py | Phase3B局部双头、真实区域特征、指标、服务与界面 |
| meddeep/data、evaluation、visualization | 来源审计/区域格式、检索指标、热图几何 |
| configs | 已冻结实验配置；Phase4不修改研究参数 |
| scripts | 数据获取、复现、只读检查、最终打包脚本 |
| scripts/archive | 一次性接口探测脚本，归档而非生产入口 |
| tests | 数学/缓存工程不变量和显式启用的真实集成 |
| data、indexes、checkpoints、outputs | 本地数据、版本缓存、正式权重、全部实验记录；默认不公开提交 |
| docs/assets | 经筛选可公开的真实界面截图与NIH案例 |
| docs/evidence | 从真实历史报告提取的紧凑指标、训练记录和来源哈希 |

不删除正式模型、manifest、训练日志、成功/失败结果或旧入口。生成的pytest临时目录与探测下载内容不进入发布包；未知本地文件不自动清除。公开包采用允许清单重新复制源码/文档，避免宽泛执行git add带入运行资产。

`requirements-lock.txt` 与 `requirements-gpu-lock.txt` 为历史快照；Phase4提供新的精简依赖闭包快照，不覆盖历史记录。CPU/GPU主环境保持分离，不改系统Python或原始Conda环境。
