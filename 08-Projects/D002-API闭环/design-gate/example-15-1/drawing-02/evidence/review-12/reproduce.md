# 轴类图纸 T-005 复核

[通用检查清单](../../../../../../../01-SolidWorks/GB-DRAWING-CHECKLIST.md) · [本项目参数来源](../../../parameter-sources.md) · [单阶段试验](experiments.md)

## 复现步骤

在 Windows、SolidWorks 2023、Windows PowerShell 5.1 STA 和带 pdftoppm 的环境执行。先读仓库 AGENTS.md、指挥台、路线图。以下命令从仓库根目录执行。在独立工作副本中运行，不覆盖归档。用新名称作为 `-Names`。原始阶段目录和引用的 SLDPRT 须一起保留。使用仓库中的参数、特征和图纸模板路径，保持两次输入一致。若已有用户会话，脚本会停止，禁止结束用户进程。

```powershell
$d='08-Projects/D002-API闭环/design-gate/example-15-1/drawing-02'
$x="$d/evidence/review-12"
powershell.exe -NoProfile -STA -ExecutionPolicy Bypass -File 01-SolidWorks/test-drawing-pipeline.ps1 -ParameterJson "$d/drawing-parameters.json" -ProjectStages "$d/scripts"
foreach ($name in 'check-A','check-B') {
    if (Test-Path "$d/review-12/$name") { throw '选择未使用的运行名称' }
    powershell.exe -NoProfile -STA -ExecutionPolicy Bypass -File "$x/run.ps1" -Names $name
    if ($LASTEXITCODE) { throw "出图失败 $name" }
}
python -X utf8 -B "$x/check.py" review-12/check-A review-12/check-B
python -X utf8 -B "$x/regions.py" review-12/check-B check-B-details
powershell.exe -NoProfile -STA -ExecutionPolicy Bypass -File "$x/regress.ps1" -OutputDirectory "$x/new-regression"
Push-Location 03-Python
try { $env:PYTHONPATH="$pwd/src;$pwd"; python -X utf8 -B -m unittest discover -s tests/unit } finally { Pop-Location }
```

## 如何判断

- `run.ps1` 从已保存的零件副本开始，每次启动独立 SolidWorks 进程。对照 `solidworks-process.log` 中 PID 和启动时间，确认已退出。重建阶段和导出前重开阶段都须通过 AnnotationGeometry。最终取 `run.log`，不要用中间阶段的预览替代。
- `check.py` 对照 review-11/run-B 的重开记录，按名称核对尺寸、形位公差特征和基准对应尺寸，同时检查 PDF、DWG、PNG 文件头及原生文件非空。SLDDRW 的真实性以 SolidWorks 重开日志为准。
- `regions.py` 只渲染实际 PDF。使用主视图位置、轴长、键槽所属段的终止位置和各视图包络计算局部，比较外置尺寸、括号、中心线、螺纹、标题和符号范围。适用于此五视图 A2 横向布置。第二根轴需复核视图顺序、图幅、定位肩对应关系。
- `regress.ps1` 逐次在新目录运行真实导出入口，检查预期拒绝原因、源图未变及零导出。依次覆盖 review-11/run-B 的 GB 标注，review-08/run-A 的引线落点，review-09/run-A 的尺寸线和界线，review-10/run-A 的缩字以及 review-10/variant 的圆弧压字。编译或打开失败不能作为拦截证据。
- 公差代号和上下偏差使用原生配合公差字段，禁止替换真实尺寸值。公差方向以图面箭头端最后一段对实际目标面投影判定。粗糙度同时检查显示文字，避免只有属性回读正确而纸面空白。
- 只改工程图及其核对流程。DWG 导出配置与跨软件验收归 T-006。
