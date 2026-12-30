# Drawing-02 reproduction and checks

[Round 3 native checks, full sheets and known limits](evidence/round-3/README.md) · [run A](review-08/run-A/) · [run B](review-08/run-B/). Status remains PARTIAL. When invoking a stage directly, pass `-ConfigurationJson` with `drawing-parameters.json` to GdtProbe, FinishProbe, PrintLayoutFix and ExportFinalProbe. Keep the part referenced by each drawing in its original location.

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

Plot the exported DWG with 01-SolidWorks/plot-shaft-dwg.ps1 and AutoCAD 2023 Core Console. Pass the A2 full-bleed media name, 594 mm width and 420 mm height. The GB DWG is the deliverable. The raw export is retained locally. The PDF generated from the GB DWG is included for comparison.

For CAXA CAD 2023, choose **文件 → 打开**, set the file type to DWG, and select `D002-15-1-gb.dwg`. The CAXA font directory contains `gbenor.shx` and `gbcbig.shx` copied from AutoCAD 2023. Check the Chinese title block and numeric dimensions after opening.

The previous stalled auxiliary probe was stopped by PID after matching its command line. Its log was empty and lacked per-call markers. There is no evidence identifying the exact call within the connection, open, and initial document setup interval. SolidWorks remained running. The later independent probes logged elapsed calls and completed.

状态：待审核。T-001 最近一次一键运行在基础阶段 Visible silhouette D4 触发 300 秒无日志超时，未生成新的最终交付文件。
