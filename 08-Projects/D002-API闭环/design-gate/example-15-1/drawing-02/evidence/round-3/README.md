# T-001 第三轮实机复核

2026-12-30 · [Issue #10](https://github.com/milesy960-commits/Mechanical-Engineering-AI/issues/10) · `drawing-02` 从 `361f1b4` 继续。状态 **PARTIAL — ENTRYPOINT PARITY PENDING**。本轮只验证出图流程，不用于制造。

## 交付与冷启动

| 最终批次 | 进程记录 | 重建 | 重开和导出 | 整图与文件 |
|---|---|---|---|---|
| A | [PID 32680 已退出](../../review-08/run-A/solidworks-process.log) | [通过](../../review-08/run-A/stages/12-PrintLayoutFix/run.log) | [通过](../../review-08/run-A/run.log) | [PNG](../../review-08/run-A/D002-15-1.png) · [SLDDRW](../../review-08/run-A/D002-15-1.SLDDRW) · [PDF](../../review-08/run-A/D002-15-1.pdf) · [DWG](../../review-08/run-A/D002-15-1.dwg) |
| B | [PID 41440 已退出](../../review-08/run-B/solidworks-process.log) | [通过](../../review-08/run-B/stages/12-PrintLayoutFix/run.log) | [通过](../../review-08/run-B/run.log) | [PNG](../../review-08/run-B/D002-15-1.png) · [SLDDRW](../../review-08/run-B/D002-15-1.SLDDRW) · [PDF](../../review-08/run-B/D002-15-1.pdf) · [DWG](../../review-08/run-B/D002-15-1.dwg) |

两次运行前均无 SLDWORKS.exe。A 完全退出后才启动 B。B 有两次超时后重试成功，故这两次成功未连续发生。两轮各 15 个阶段，5 个视图、23 个关联尺寸、4 个基准、7 个公差框、10 个粗糙度符号。图框检查含全部 52 个非模板标注。主视图只在 LeftViewProbe 阶段按原逻辑左移 24 mm，后续无 VIEW MOVED。见[阶段索引](stage-log-index.tsv)和[交付文件 SHA-256](files.tsv)。

两张最终 PNG 的 SHA-256 均为 `32A9565E9F8C4C9916768C177FF3F681F7726FC667FFC88603E205A7A2F8A416`。下列尝试单独归档，不计入通过次数。

| B 的尝试 | 最后记录与结果 |
|---|---|
| [PID 14560](diagnostic/interrupted-B/watchdog-timeout.log) | 基础图 D3 已添加，停在 Associating D4。具体阻塞调用未知。守护脚本超时后[已清理](diagnostic/interrupted-B/cleanup.log)。 |
| [PID 29212](diagnostic/interrupted-export-B/watchdog-timeout.log) | [重建通过](diagnostic/interrupted-export-B/stages/12-PrintLayoutFix/run.log)，[重开检查](diagnostic/interrupted-export-B/stages/13-ExportFinalProbe/run.log)最后记录为主视图 BEFORE GetPolylines7。恢复工作时核对隐藏窗口及启动身份，确认该实例和子阶段 40044 [已退出](diagnostic/interrupted-export-B/cleanup.log)。日志末尾 RPC 错误发生在清理后。 |
| [PID 41440](../../review-08/run-B/solidworks-process.log) | 未调整导出配置或超时阈值，重新从零件开始完整通过。两次阻塞的根因未确认。 |

## 第 1 至 3 项实测

表中坐标以纸张左下角为原点，单位 mm。两次最终冷启动的读数一致。[原生明细](native-alignment.tsv)按重建、重开分别列出。[PNG 读数](png-measurements.tsv)来自两张 5145 × 3638 整图，按纸宽换算每像素约 0.1155 mm。B、D 读数差半像素。

| 项目 | 对应尺寸 | 尺寸线 X | 重建偏差 | 重开偏差 | PNG 偏差 | 判定 |
|---|---|---:|---:|---:|---:|---|
| 基准 A | D3，左 Φ65 | 212.24 | 0 | 0 | 0.0000 | 下侧，挂接保留 |
| 基准 B | D7，右 Φ65 | 432.24 | 0 | 0 | 0.0577 | 上侧，挂接保留 |
| 基准 C | D1，Φ55 | 103.24 | 0 | 0 | 0.0000 | 下侧，挂接保留 |
| 基准 D | D4，Φ70 | 297.24 | 0 | 0 | 0.0577 | 上侧，挂接保留 |
| 对称度，A-A | 槽宽 16 | 165.88 | 0 | 0 | 0.0000 | 引线从 Y 133.50 到 113.00 |
| 对称度，B-B | 槽宽 20 | 306.22 | 0 | 0 | 0.0000 | 引线从 Y 135.50 到 115.00 |

A–D 使用对应直径的圆柱轮廓挂接。逐一检查三角底边中心、三角方向、外侧连线、附着对象和悬空状态，重开后再核对来源轴段与半径。C、D 对应的直径尺寸线随标记一起避开剖切位置，原始尺寸值及公差保持不变。对称度采用 0.05 mm 的程序判定限（本轮实现选取，实测为 0），基准限值为用户指定的 1 mm。

| 指定干涉 | 重建和重开后的结果，A、B 两轮相同 |
|---|---|
| 0.015 跳动框 | 框顶 Y 183.80，所在轴段下缘 Y 202.70，净距 18.90 |
| 右端 Ra 1 与 B | 引线最大 X 416.24，距 B 连线 16.00，距 B 字母框左边 12.50，未横穿 |
| Φ4 孔注与 16 界线 | 端视图 16 左界线 X 494.64。文字最右 X 482.2053，横向间隙 12.4347。引线最右 X 492.8338，间隙 1.8062 |
| Ra 1.6 与剖切 A | 符号及文字左界 X 102.4962，A 保守文字框右界 X 82.9029，横向间隙 19.5933 |

[两轮间隙数据](clearances.tsv)中的数值均为纸面坐标差。首次试跑发现 Φ70 尺寸文字与槽边干涉。最终按直径位置处实际可用高度排布，D1、D3、D4、D7 的文字估计最小间隙依次为 0.1870、4.6187、0.5996、4.6187 mm。D1 处空间较窄，排版时将公差与配合代号之间的原生空格对准轮廓线。未改字体、尺寸或公差。

## 导出前检查与反向测试

- [原件一致性](negative-361f1b4/fixture.log)记录了 `361f1b4` 的 Git blob。实际调用共享 ExportFinalProbe，在副本上重建并检查。[原图测试](negative-361f1b4/result.json)退出码 1，源 SHA-256 前后一致，未生成 PDF、DWG。[失败明细](negative-361f1b4/failures.txt)共 23 条，包括同一处干涉触发的多项检查，不能当成 23 个独立缺陷。
- 原图 A–D 偏差依次为 16、30、16、30 mm，A、C 连线穿过轴身。两条对称度引线最大偏差 17.20、23.30 mm。0.015 框侵入轴身 2.10 mm。右端 Ra 1 穿过 B，Φ4 孔注压 16 界线，左侧 Ra 1.6 压剖切字母 A。见[完整重开日志](negative-361f1b4/rejected/run.log)。
- [试跑图](diagnostic/first-pair/run-A/D002-15-1.png)仅作回归样本。还原同哈希零件引用后，用最终版再次调用，发现 D1、D3、D4 三条失败记录。D4 文字侵入槽边 3.4004 mm，进程在导出前以 1 退出。见[拒绝原因](negative-diameter/run.log)和[零件哈希](negative-diameter/result.log)。
- [反向测试脚本](../../../../../../../01-SolidWorks/test-annotation-geometry.ps1)要求具体失败行、非零退出、原件不变、无导出。启动失败、编译错误、找不到引用、崩溃均无法通过脚本。
- [语法与编译](syntax.log)、[默认执行策略的流水线测试](pipeline-test.log)、[图框边界 11 项](box-test.log)、[Python 单测 628 项](python-tests.log)、[守护脚本](watchdog-test.log)。

## 实现边界与遗留

- shared-implementation　[共享检查器](../../../../../../../01-SolidWorks/drawing-stages/AnnotationGeometry.cs)由 PrintLayoutFix 在重建后、ExportFinalProbe 在重开重建后调用，失败便中止。检查按纸面外框与线段相交判断。五个视图的可见轮廓由 GetPolylines7 分段读取并按视图比例、位置转换。公差框、基准、粗糙度、注释文字分别与其他标注、尺寸文字、尺寸线和界线、轮廓比较。单独检查引线穿其他标注和基准连线。最终每次检查对象包括 33 个标记外框、68 个文字障碍、2025 个线段和 34 段引线。
- 对称度直接改引线端点会在重建时[吸回槽边](diagnostic/leader-snapback.log)。现按各剖视图原生槽宽箭头创建视图内草图点，原生公差框挂在点上。该点没有与尺寸建立自动联动关系。手动拖动后的跟随行为未验证，移动尺寸后须重新检查或重新生成。
- native-app-version　SolidWorks 2023 SP5.0，31.5.0。诊断进程 24336 读取视图级剖切字母的 GetTextInBoxWidthAtIndex 时发生 [sldapiu.dll 访问冲突](diagnostic/event-1000.log)。详见[调用栈](diagnostic/view-text-width.log)。已改用显示字母原点和原生字高构造一字高的方框。精确字形轮廓、线宽影响及弧线离散误差未验证。该检查面向直轴、竖直直径尺寸、直剖切和竖直槽宽，不能代替全部制图审查。
- codex　已实机验证。[进程记录](diagnostic/sessions.log)包括诊断与最终两轮。临时实例 35008 因移走了试跑目录中的引用零件而无法正常退出，38956 在回读时无进展，原因未知。两者均核实 PID、启动时间和无窗口状态后清理，异常尝试不计验收。已补充打开副本返回错误时的清理路径，该分支未单独复测。[初次试排](diagnostic/probes/check06-layout.log)还检出 D 三角与配合代号文字框接触，最终保留了该处原有的文字高度。
- chatgpt-work　未独立复现。仍为 PARTIAL。原 `check-drawing-annotations.ps1` 未完成，不作验收依据。本轮未处理引线落在角点、未改 DWG 导出配置，未验证独立 DWG 查看器中的字体和打印效果。未合并 `drawing-02-step1` 或 PR #6。

- [最终进程检查](process-final.log)显示 SLDWORKS.exe 为 0。基础模板路径和 `ISheet.GetTemplateName()` 留在 [A 基础日志](../../review-08/run-A/stages/00-base/run.log)与 [B 基础日志](../../review-08/run-B/stages/00-base/run.log)。CI 未验证。

## 复现

在工作树根目录用 Windows PowerShell 5.1 STA 操作。使用新的输出目录，保留引用的零件文件。输入为 `drawing-02/review-07/run-A/stages/00-base/SteppedShaft-00-base.SLDPRT`、上级目录的 `shaft.json` 与 `model-02-input.json`、项目下的 `drawing-parameters.json` 与 `axial-dimensions.json`，模板为 `gb_a2.drwdot`。生产入口为 `01-SolidWorks/run-engineering-drawing-watchdog.ps1` 调用 `01-SolidWorks/generate-engineering-drawing.ps1`。重现负例及整图测量的命令如下。

```powershell
$dir = '08-Projects/D002-API闭环/design-gate/example-15-1/drawing-02'
.\01-SolidWorks\test-annotation-geometry.ps1 -Source "$dir/review-07/run-A/D002-15-1.SLDDRW" -ParameterJson "$dir/drawing-parameters.json" -OutputDirectory "$env:TEMP/drawing-negative-$(New-Guid)"
python -B 09-Testing/measure-drawing-alignment.py "$dir/review-08/run-A" "$dir/review-08/run-B"
```
