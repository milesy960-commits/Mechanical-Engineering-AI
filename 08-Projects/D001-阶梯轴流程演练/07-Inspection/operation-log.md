# D001 实际操作记录（R00，未完成）

日期2026-12-21，Windows 本机时间；分段用时为现场时钟/文件时间近似，CLI三项为实测计时。17:05:27 初始化至17:22:03校验结束约16分36秒；随后归档。未记录每次鼠标动作的精确耗时。

| 步骤 | 实际命令/操作 | 结果/用时 |
|---|---|---|
| 1 | cd 03-Python；PYTHONPATH=src；PYTHONUTF8=1；python -m mechcalc.init_project --id D001 --name '阶梯轴流程演练' --design-type transmission_shaft | 退出0；0.183秒；初始化未完成 |
| 2 | Copy-Item 03-Python/examples/verification-shaft-textbook.json 至 01-Inputs/textbook-example-15-1.json；读例题及PDF页图；填写project-brief | 复制/写入0.299秒，不自编工况；查阅选型页另计 |
| 3 | python -m mechcalc.verify <项目>/03-Verification/verification-input.json --output <项目>/03-Verification/verification-report.json | 退出0；0.327秒；仅声明项整体通过 |
| 4 | sw_status → sw_launch；SolidWorks新建零件、画圆、智能尺寸及三次合并凸台拉伸；Ctrl+S保存原件、Ctrl+W关闭、Ctrl+O重新打开 | 真机建模成功；约17:06–17:13（约7分钟，含教材几何选定）；未放行 |
| 5 | 观察所有前台弹窗；常规对话框原文/处理逐次转录 | 与第4、6、7步重叠；未观察到关键词警告弹窗；无自动背景事件日志 |
| 6 | 评价→测量，点选三个圆柱面；Win+Print逐次截图；Copy-Item至证据目录 | 55/65/70 mm，单实体截图；约17:13–17:16（约3分钟）；中段无P0字段、BOM未取得 |
| 7 | Ctrl+W关闭原件；Copy-Item 原件至不同路径副本；Get-FileHash；Ctrl+O副本；双击凸台-拉伸3、D1@草图3→60、Ctrl+Q；测量60；再编辑55、Ctrl+Q、Ctrl+S，测量55、截图，Ctrl+W；Get-FileHash | 修改及恢复均重建成功、原件哈希完全相同；约17:16–17:20:27（约4.5分钟） |
| 8 | PYTHONPATH=src；python -m mechcalc.verify_drawing <项目>/checklist.json <项目>/03-Verification/verification-report.json \| Set-Content -Encoding utf8 <项目>/07-Inspection/drawing-verification-report.json | 17:22:03完成；CLI 1.401秒；退出1、未完成、11条阻塞、26份合格证据；清单填写约1.5分钟 |
| 9 | 写入09-Lessons-Learned/lessons-learned.md | 已逐条记录，未改工具；约17:22之后 |
| 10 | project.json登记两件本地原生文件的相对路径、真实SHA-256；归档JSON、文本和原始小体积证据；最终Git状态见提交结果 | 原件未放行，副本为中间件，均不入库；远程归档不包含其他工作树内容 |

P1实测阻塞分类：未核验项8、缺证据2、缺必验项1；未处理警告0、验算不满足0。未声明的必验项数组为空是因为未取得有效BOM，无法实例化，不代表必验项已经全部核验。校验器不判断设计正确性。下一步应先评审通用缺口，不直接改变规则或开始第二案例。

全量回归实际执行：03-Python 中 PYTHONPATH=src、PYTHONUTF8=1，python -m unittest discover -s tests/unit；601项全部通过（21.720秒，退出0）。未修改工具代码。
