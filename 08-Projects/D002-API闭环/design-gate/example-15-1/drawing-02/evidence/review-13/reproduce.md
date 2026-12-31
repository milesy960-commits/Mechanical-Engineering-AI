# review-13 复现与判定

在独立的 t005-gb 工作区根目录执行。需要 SolidWorks 2023 SP5.0、Windows PowerShell 5.1 STA、Python 和 pdftoppm。启动前应无 SolidWorks 进程，运行时不连接其他会话。保留 review-07 的零件及旧图的引用目录。下列运行名称每次须换新。

```powershell
$p='08-Projects/D002-API闭环/design-gate/example-15-1/drawing-02'
$x="$p/evidence/review-13"
powershell -NoProfile -ExecutionPolicy Bypass -File 01-SolidWorks/test-drawing-pipeline.ps1 -ParameterJson "$p/drawing-parameters.json" -ProjectStages "$p/scripts"
if ($LASTEXITCODE) { throw '流水线检查失败' }
foreach ($n in 'verify-A','verify-B') {
    if (Test-Path "$p/review-13/$n") { throw '需要新目录' }
    powershell -NoProfile -STA -ExecutionPolicy Bypass -File "$x/run.ps1" -Names $n
    if ($LASTEXITCODE) { throw "失败 $n" }
}
python -X utf8 -B "$x/check.py" review-13/verify-A review-13/verify-B
if ($LASTEXITCODE) { throw '重开记录不一致' }
powershell -NoProfile -STA -ExecutionPolicy Bypass -File "$x/regress.ps1" -OutputDirectory "$x/new-regression"
if ($LASTEXITCODE) { throw '旧图未按预期拒绝' }
Push-Location 03-Python
try { $env:PYTHONPATH="$pwd/src;$pwd"; python -X utf8 -B -m unittest discover -s tests/unit } finally { Pop-Location }
Get-Process SLDWORKS -ErrorAction SilentlyContinue
```

## 复核要点

- 以两次 solidworks-process.log 区分冷启动。分别检查 12-PrintLayoutFix 的 REBUILT 及最终 run.log 的 REOPEN。两个阶段都必须零失败。由 check.py 对照 review-12/run-B 的 23 个尺寸、7 个公差框和 4 个基准，逐一比对所有 Ra 显示、末段方向、关联和可见轮廓落点。检查附带 DWG、PDF、PNG 文件头。跨 CAD 复验留给 T-006。
- 反测在单个独立 SolidWorks 会话内依次打开旧图副本。legacy 保存改动前的参数及目标，只有相对路径随目录调整。变型图另用 closeout 参数。原图载入或编译失败不能代替检查。须有对应失败对象、导出前拒绝信息、源图前后哈希一致且零导出。
- 按图纸空间米值计算，日志以 mm 表示。RA_OUTSIDE 的 signed_mm 是箭头相邻顶点相对落点在外法向上的投影，正值表示从材料外侧接近。CUT_CONTACT 使用视图显示线段对标注外包框，包含纸面余量。LEADER_CROSS 检查不同引线折段的交叉。剖切符号仍限定为当前竖直单直线，字母范围用保守字格。各挂点与视图草图关联，改变模型后需重新核对。
- 两处设计选择的粗糙度从 drawing-parameters.json 读取。leader-plan.json 提供所属段、侧别、面类型及参数键。其余既有粗糙度仍用原计划。第 6 项波浪线属已知限制。GetPolylines7 历史超时另立后续任务。
