# T-001 第四轮 · 引线落点与冷启动

[Issue #10](https://github.com/milesy960-commits/Mechanical-Engineering-AI/issues/10) · [PR #6](https://github.com/milesy960-commits/Mechanical-Engineering-AI/pull/6) · drawing-02 · 基线 6ca2c89。仅作流程验证，未放行制造。

## 结论

**PARTIAL — ENTRYPOINT PARITY PENDING**。Codex 完整冷启动共 7 次，流程跑通 3 次（3、6、7），最终版连续通过 2 次（6、7）。1 次超时、1 次崩溃、2 次重建检查拒绝。单阶段探查、预期失败的回归测试不计入完整尝试。无目标段因过短而豁免。

| 批次 | 原生图 | 输出 | 过程 |
|---|---|---|---|
| 6 · A | [SLDDRW](../../review-09/run-A/D002-15-1.SLDDRW) | [PDF](../../review-09/run-A/D002-15-1.pdf) · [PNG](../../review-09/run-A/D002-15-1.png) · [原始 DWG](../../review-09/run-A/D002-15-1.dwg) | [重建](../../review-09/run-A/stages/12-PrintLayoutFix/run.log) · [重开](../../review-09/run-A/run.log) |
| 7 · B | [SLDDRW](../../review-09/run-B/D002-15-1.SLDDRW) | [PDF](../../review-09/run-B/D002-15-1.pdf) · [PNG](../../review-09/run-B/D002-15-1.png) · [原始 DWG](../../review-09/run-B/D002-15-1.dwg) | [重建](../../review-09/run-B/stages/12-PrintLayoutFix/run.log) · [重开](../../review-09/run-B/run.log) |

[连续运行日志](pair-6.log)确认 PID 21176 完全退出后才启动 PID 20416，两次启动前均为 0。[阶段索引](stages.tsv)共 30 条。[60 次落点读数](landings.tsv)来自两图各 15 项的重建、重开，逐项一致。最靠近轴段端部的是 D1 的 Ra1.6，余量占段长 21.3%。轴肩两处落在 X=414.24 mm，Y 分别为 271.70 和 198.70 mm。A-A、B-B 的侧面、底面均与对称度分开。

[PDF 矢量复测](pdf.tsv)以 [PyMuPDF 脚本](../../../../../../../09-Testing/verify-leader-pdf.py)核对 30 个箭头填充顶点和末段线段，最大误差 0.0455 mm，程序判定限 0.10 mm。[整图复测](png.tsv)中基准、对称度最大偏差 0.0577 mm，原生横向偏差均为 0。两张整图 PNG 的 [SHA-256](files.tsv) 相同，原生文件、PDF、DWG 的文件哈希不同。

## 检查依据

- [轴段](../../../shaft.json)给出起点、长度和直径。[特征](../../../model-02-input.json)给出端部倒角、轴肩圆角及槽宽、槽深。[目标表](../../leader-plan.json)把符号、视图、轴段、方向与期望位置分开配置。同一视图内同文字符号按创建顺序对应，不能按箭头最近的轴段反推目标。若人工重排或替换同值符号须复核顺序。
- [投影计算](../../../../../../../01-SolidWorks/drawing-stages/LeaderPlan.cs)使用模型原点到图纸的变换和平面比例，按当前视图位置换算草图坐标。主视图轴向为 X，剖面槽口朝右。圆柱落点限定于全长的 15% 至 85%，另扣除倒角、圆角。轴肩剔除 R2 后按上下两段直边分别放置，键槽侧面以半槽宽和圆弦交点计算，槽底以半径减槽深计算。端点额外退让 0.01 mm，检查垂直方向偏差限 0.001 mm（本轮程序选值）。目标仅覆盖已有标注。
- [原生检查](../../../../../../../01-SolidWorks/drawing-stages/AnnotationGeometry.cs)在重建及重开后分别读取显示箭头、可见直线和挂接状态，逐项检查坐标和重合，缺项拒绝导出。保留原基准、对称度、文字和图框检查。视图内的草图点保持与视图的相对位置，零件尺寸改变或手动调整后必须重新生成或复核。旧版 check-drawing-annotations.ps1 仍不作验收依据。
- [粗糙度参数](../../drawing-parameters.json)列有两条第 2 段说明，未单列第 4 段。沿用 6ca2c89 图中 D1、D2、D4 的 Ra1.6 及 D3、D7 的 Ra1，未修改设计值。第 4 段设计依据待确认。
- [探查一](probe-one.log)记录旧图副本实际坐标。[探查二](probe-two.log)中 SetLeaderAttachmentPointAtIndex 返回真，重建后坐标未变，故弃用该方法。两次均为单阶段诊断，不计作完整流水线。进程记录见 [一](probe-one-process.log)、[二](probe-two-process.log)。

## 反向测试

[测试脚本](../../../../../../../01-SolidWorks/test-leader-landings.ps1)调用实际 ExportFinalProbe，输入 [review-08 原图](../../review-08/run-A/D002-15-1.SLDDRW)。[结果](negative/result.json)为退出 1、零导出、源文件哈希未变。[15 条逐项失败](negative/failed-leaders.log)包括五个圆柱面粗糙度、两个径向跳动、两个圆柱度、轴肩 Ra2 和轴向跳动，以及两个剖面各两处槽面。[原始日志](negative/rejected/run.log)另列 4 处重合，合计 19 项。旧图的 visible 字段仅表示目标直线在该轴向或径向位置可见，仍须满足固定坐标及区间。

最终版重新调用[同一基线](final-negative/result.json)，[20 项失败](final-negative/rejected/run.log)含原 19 项和右端 Ra1、Ra2 相交。源图 Git blob 为 6922cb9323811390d3a9e08a5dffbdad7961684b。对[第 3 次图](attempt-3/D002-15-1.SLDDRW)加 -CheckInterference 再运行，[三项新增干涉](conflicts/rejected/run.log)均被拒绝，[零导出](conflicts/result.json)。两次均对复制件操作，未写源图。

## 冷启动与复现

在工作树根目录使用 Windows PowerShell 5.1 STA。用 [run.ps1](run.ps1) 的 Names 参数指定两个新的目录名。守护脚本无日志超时 300 秒，总时限 1800 秒。保留每个目录中的 stages/00-base 引用零件。重跑反例时传入新的 OutputDirectory。

1. [第 1 次](attempt-1/watchdog-timeout.log)在 [基础图](attempt-1/stages/00-base/run.log)读取可见轮廓时超时，尚未执行 D4，根因未知。[当时代码差异](attempt-1.diff)与[进程清理](attempt-1/cleanup.log)均保留。看门狗输出中的超时行按控制台原文记录。
2. [第 2 次](pair-2.log)改为投影选边。[全部 15 个落点通过](attempt-2/stages/12-PrintLayoutFix/run.log)，但改变了 D1 和 D3 第一条选边的方向，导致 C、A 翻到上方。[4 条干涉](attempt-2/rejected.log)被原有检查拦截，未进入最终导出。[PID 14544 退出](attempt-2/solidworks-process.log)。失败时参数见[旧目标表](attempt-2/leader-plan.json)。归档失败目录仅保留诊断证据，不作为可重开交付件。
3. [第 3 次](attempt-3/solidworks-process.log)完整跑通。[重建](attempt-3/stages/12-PrintLayoutFix/run.log)、[重开](attempt-3/run.log)、[PDF 复测](pdf-A.tsv)及[整图对齐](png-A.tsv)通过，但放大[图纸](attempt-3/D002-15-1.pdf)发现 D1 径向跳动引线折回自身框内、D2 粗糙度尖端与直径箭头接触、右端两个粗糙度引线相交。计为流程成功，排版未验收，未作为最终交付。已为以上三类问题补充导出前检查。
4. [第 4 次](pair-3.log)保存基础图后进程崩溃。[Windows 事件 1000](event-4.log)记录 PID 0x6734（26420）、slduiu.dll、0xc0000005。看门狗读取短时出现的 PID 31372 启动时间失败。具体崩溃触发原因未知。[最后日志](attempt-4/stages/00-base/run.log)和[清理记录](cleanup-4.log)留存。

5. [第 5 次](pair-5.log)已通过新增三类检查，右端 Ra1 符号框右侧 X=450.5389 mm 与 A6、A7 界线 X=450.2400 mm 相交。[原始检查](attempt-5/stages/12-PrintLayoutFix/run.log)报两条 ON_LINE，导出前中止。[PID 25096 退出](attempt-5/solidworks-process.log)。最终将符号左移 2 mm，箭头不动。

6. [A 进程](../../review-09/run-A/solidworks-process.log)完成 15 个阶段并退出。
7. [B 进程](../../review-09/run-B/solidworks-process.log)完成 15 个阶段并退出。

## 稳定性改动与适用边界

[直径关联](../../../../../../../01-SolidWorks/SteppedShaftDrawing.cs)按投影坐标选取母线，优先段中点，不再遍历整幅视图的轮廓和每一条边。首选边顺序从项目目标表读取，保持基准原有方向。日志逐次记录 SelectByID2 和 AddVerticalDimension2。预排直径文字时用槽参数推算槽唇，省去一次主视图 GetPolylines7。重建和重开后仍分别对每个视图调用一次，避免复用旧轮廓。第三轮 D4 关联及 GetPolylines7 两处超时的根因均为**未知**。不能据本次成功推断问题根除。

- shared-implementation　[生成入口](../../../../../../../01-SolidWorks/generate-engineering-drawing.ps1)、[阶段脚本](../../../../../../../01-SolidWorks/drawing-stages)、[项目镜像](../../scripts)。
- [语法](syntax.log)、[参数与镜像](pipeline-test.log)、[图框](layout-test.log)、[Python 单测](unit.log)。CI 另行核实。
- native-app-version　SolidWorks 2023 SP5.0。DWG 仅原始导出，后续单列配置、AutoCAD 和 CAXA 打开与打印验收。
- chatgpt-work　独立运行未验证。第二根轴不同几何及视图比例的通用性未验证。两项均列为后续任务。
## 放大检查

| 位置 | 第 3 次 | 最终 A | 修正结果 |
|---|---|---|---|
| D1 径向跳动 | [原框](before-radial.png) | [复测](after-radial.png) | 引线从框右侧伸出，X 由 87.6559 到 94.4060 mm |
| D2 直径 | [原箭头](before-diameter.png) | [复测](after-diameter.png) | Ra1.6 与直径箭头横向分开 8.4 mm |
| 右端轴肩 | [原引线](before-shoulder.png) | [复测](after-shoulder.png) | Ra1 移至 B 右侧，与 Ra2 分开，距 A6/A7 界线 1.7011 mm |
| A-A 键槽 | [原位置](before-key-A.png) | [复测](after-key-A.png) | 侧面、槽底及对称度均为不同挂点 |
| B-B 键槽 | [原位置](before-key-B.png) | [复测](after-key-B.png) | 侧面、槽底及对称度均为不同挂点 |

局部图直接用 pdftoppm 按 254 dpi 渲染。检查聚焦本轮指定的引线、尺寸文字和既有干涉项，未完成全图每个字形的人工验收。

## 回归与归档

[上一轮反向测试](prior-regression/result.json)、[看门狗正反测试](watchdog-test.log)及[进程清点](process-final.log)。628 项 Python 单测通过。CI 未验证。检查日志保留工具原始输出。attempt 目录中的图纸为失败或未验收快照，移动后外部引用可能仍指向原运行目录，仅最终 review-09 中的两套文件用于此次复核。

用 Windows PowerShell 5.1 STA 运行以下命令，反向测试输出必须选用新目录。PDF 复核依赖 PyMuPDF，PNG 复核依赖 Pillow。

```powershell
$d='08-Projects/D002-API闭环/design-gate/example-15-1/drawing-02'
$e="$d/evidence/round-4"
& ./01-SolidWorks/test-leader-landings.ps1 -Source "$d/review-08/run-A/D002-15-1.SLDDRW" -ParameterJson "$d/drawing-parameters.json" -OutputDirectory "$env:TEMP/leader-$(New-Guid)"
& ./01-SolidWorks/test-leader-landings.ps1 -Source "$e/attempt-3/D002-15-1.SLDDRW" -ParameterJson "$d/drawing-parameters.json" -OutputDirectory "$env:TEMP/conflict-$(New-Guid)" -CheckInterference
python -B 09-Testing/verify-leader-pdf.py "$d/review-09/run-A" "$d/review-09/run-B"
python -B 09-Testing/measure-drawing-alignment.py "$d/review-09/run-A" "$d/review-09/run-B"
```
