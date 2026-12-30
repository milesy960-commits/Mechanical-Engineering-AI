# Drawing-02 reproduction and checks

[T-001 收尾实测](evidence/closeout/README.md) · [目标映射](leader-plan.json) · [参数变更](evidence/closeout/params/drawing-parameters.json)。按符号类型、视图及位置识别，数值用于回读核对。正式参数保留在 drawing-parameters.json。执行前确认已安装 SolidWorks 2023、GB A2 图纸模板及 pdftoppm。将 review-10 下的原生图与 stages/00-base 中的引用零件一起保留。后续为 DWG 配置和两款 CAD 验收，以及第二根轴通用性验证。

[第四轮引线检查与失败现场](evidence/round-4/README.md) · [落点配置](leader-plan.json)。[最终 A](review-09/run-A/) · [最终 B](review-09/run-B/)。共 7 次完整尝试，3 次跑通，最终两次连续通过。第四轮已验收。图纸只用于流程验证。执行入口和基线要求见第四轮记录。单独调用 DwgLayoutProbe 也须传入配置文件。

[Round 3 native checks, full sheets and known limits](evidence/round-3/README.md) · [run A](review-08/run-A/) · [run B](review-08/run-B/). When invoking a stage directly, pass `-ConfigurationJson` with `drawing-parameters.json` to GdtProbe, FinishProbe, PrintLayoutFix and ExportFinalProbe. Keep the part referenced by each drawing in its original location.

The approved axial chain is in axial-dimension-chain.md. This stage uses the model-02 reviewed part and the common SolidWorks 2023 drawing entry point with axial-dimensions.json. Use a GB A2 template at 1:1. Keep the referenced part and earlier drawings at their existing paths. The main-view revision PDF is a review checkpoint.

Use Windows PowerShell 5.1 STA. The reusable one-command entry point is `01-SolidWorks/generate-engineering-drawing.ps1`. It reads the part, expected shaft payload, feature JSON, `drawing-parameters.json`, the GB template directory, and `axial-dimensions.json`, then runs the main-view revision and staged probes in one fresh output directory. Run it through `01-SolidWorks/run-engineering-drawing-watchdog.ps1` for the five-minute external timeout. The scripts in this directory mirror the shared `01-SolidWorks/drawing-stages` sources for project evidence.

Run scripts/run-stage.ps1 in a fresh STA process for each item below. Pass the previous stage's saved SLDDRW as -Source and a new -OutputDirectory. When invoking RemovedSectionProbe, also pass the three values shown.

| Order | Stage | Section options |
|---|---|---|
| 1 | LeftViewProbe | First-angle projection to the right of the main view |
| 2 | RemovedSectionProbe | -SectionLabel A -SectionXMetres 0.04 -SectionColumn 0.22 |
| 3 | RemovedSectionProbe | -SectionLabel B -SectionXMetres 0.234 -SectionColumn 0.43 |
| 4 | DetailViewProbe | x=132 at 2:1 |
| 5 | AnnotationProbe | Fits and keyway dimensions |
| 6 | HoleAnnotationProbe | Left holes and pin offset |
| 7 | GdtProbe | Datum and geometric tolerances |
| 8 | FinishProbe | Surface symbols and technical text |
| 9 | FinalizeProbe | R1.6 leader and final rebuild, retaining the process-validation notice |
| 10 | LayoutFinalProbe | Display precision and label positions |
| 11 | DwgLayoutProbe | Move frames off dimension tolerance text |
| 12 | PrintLayoutFix | Adjust frame leader locations after print review |
| 13 | ExportFinalProbe | Reopen, check, and export PDF/DWG |

## 后续验收

- 单独核对 DWG 导出配置，在 AutoCAD 和 CAXA 独立打开、核对字体、标注及打印效果。下方保留历史操作说明，本轮原始 DWG 尚未通过这两套软件验收。
- 以第二根轴测试不同段长、直径、圆角、槽深及比例，验证短段拒绝和标注目标匹配。

### Historical DWG workflow

Plot the exported DWG with 01-SolidWorks/plot-shaft-dwg.ps1 and AutoCAD 2023 Core Console. Pass the A2 full-bleed media name, 594 mm width and 420 mm height. The earlier workflow targets a GB DWG. The raw export is retained locally. The PDF generated from the GB DWG is included for comparison.

For CAXA CAD 2023, choose **文件 → 打开**, set the file type to DWG, and select `D002-15-1-gb.dwg`. The CAXA font directory contains `gbenor.shx` and `gbcbig.shx` copied from AutoCAD 2023. Check the Chinese title block and numeric dimensions after opening.

The previous stalled auxiliary probe was stopped by PID after matching its command line. Its log was empty and lacked per-call markers. There is no evidence identifying the exact call within the connection, open, and initial document setup interval. SolidWorks remained running. The later independent probes logged elapsed calls and completed.
