# 在两款 CAD 中检查 DWG 副本

适用于核查 SolidWorks 导出的机械工程图是否保留可编辑尺寸、文字、公差、图层和纸面比例。示例为 A2 横向 1∶1。输入须有同一批次的 DWG、SLDDRW 重开日志和 PDF。这里的程序只采集和比对，未接入出图流水线。

[T-004 实机报告和证据](../../09-Testing/T-004/README.md) · [版本与输入摘要](../../09-Testing/T-004/environment.txt) · [Issue #12](https://github.com/milesy960-commits/Mechanical-Engineering-AI/issues/12)

## 环境与准备

本机为 Windows 10.0.26300.0、PowerShell 7.7.0、Python 3.12.10 x64。Python 依赖为 ezdxf 1.4.5、PyMuPDF 2.3 和用于 CAXA 的 pywin32 312。渲染使用 PATH 中的 Poppler `pdftoppm` 26.11.0。复算已归档数据无需安装 CAD。以下在仓库根目录、同一 PowerShell 会话中执行，使用已有依赖或在临时虚拟环境中安装。

```powershell
$ErrorActionPreference = 'Stop'
$b = '02-CAD-CAXA/dwg-audit'
$r = '09-Testing/T-004'
$d = '08-Projects/D002-API闭环/design-gate/example-15-1/drawing-02/review-11/run-B'
$w = Join-Path $env:TEMP ('dwg-audit-' + [guid]::NewGuid().ToString('N'))
New-Item -Path $w -ItemType Directory | Out-Null
$py = 'python'
# 仅在当前解释器缺少依赖时执行接下来三行
python -m venv "$w/venv"
$py = "$w/venv/Scripts/python.exe"
& $py -m pip install --only-binary=:all: ezdxf==1.4.5 PyMuPDF==2.3 pywin32==312
pdftoppm -v
Get-FileHash -LiteralPath "$d/D002-15-1.dwg"
```

## 离线复算

```powershell
& $py -X utf8 -B "$b/compare.py" "$d/run.log" $r "$w/tables"
if ($LASTEXITCODE) { throw '核对失败，请查看表格或异常信息' }
foreach ($app in 'autocad','caxa','solidworks') {
    $pdf = if ($app -eq 'solidworks') { "$d/D002-15-1.pdf" } else { "$r/$app/A2.pdf" }
    & $py -X utf8 -B "$b/inspect_pdf.py" $pdf "$w/render/$app" "$r/regions.json"
    if ($LASTEXITCODE) { throw "PDF 核查失败 $app" }
}
& $py -X utf8 -B -m unittest discover -s $b -p 'test_*.py' -v
```

预期三表分别为 23/23、7/7、18/18。核对 `tables` 中的 TSV 和 `inventory.json`。`render` 中的 `print.json` 给出矢量实测值，`A2.png` 为整页，其他 PNG 为同坐标局部。对照报告中列出的问题人工看图。程序没有把文字可读性作为自动通过项。负例只在内存中改动读入的日志，覆盖同名义值的偏差变更、括号丢失、基准改变及位置不唯一。

可在同一版本环境中逐字节比对 4 个表格和清单文件、84 个渲染及量测文件。不同渲染器版本可能改变 PNG 字节，需另外检查纸面结果。

```powershell
foreach ($group in 'tables','render') {
    $base = (Resolve-Path "$w/$group").Path
    $files = @(Get-ChildItem -LiteralPath $base -File -Recurse)
    $count = if ($group -eq 'tables') { 4 } else { 84 }
    if ($files.Count -ne $count) { throw "文件数不符 $group" }
    foreach ($file in $files) {
        $rel = [IO.Path]::GetRelativePath($base,$file.FullName)
        if ((Get-FileHash -LiteralPath $file.FullName).Hash -ne (Get-FileHash -LiteralPath "$r/$rel").Hash) {
            throw "字节差异 $rel"
        }
    }
}
```

## 用新副本重新取证

每次用新的临时目录。禁止对归档原件执行保存、替换字体或变更导出设置。先记录本机进程，不能借用或关闭已有 CAD 会话。每一步查看退出码、日志、文件头和哈希。遇到意外对话框先停下确认范围。

### AutoCAD 2023 简中 Core Console

```powershell
$acad = 'C:\Program Files\Autodesk\AutoCAD 2023\accoreconsole.exe'
& $py -X utf8 -B "$b/acad.py" "$d/D002-15-1.dwg" "$w/autocad" $acad
if ($LASTEXITCODE) { throw '检查 AutoCAD 日志' }
```

`acad.py` 在新目录复制 DWG，生成带绝对路径的 `audit.scr`，以 `/i 副本 /s 脚本 /l en-US` 启动独立控制台。存档的 SCR 仅用于查证，不要原样重放。对模型空间执行 `ssget` 和 `entget`，记录句柄、类型和图层，`findfile` 检查 SHX。`DXFOUT` 采用本机默认 ASCII R2007、16 位精度。`-PLOT` 使用 DWG To PDF.pc3、ISO full bleed A2 (594.00 x 420.00 毫米)、横向、窗口 (0,0) 到 (594,420)、1=1、零偏移、无样式表、打印线宽，拒绝保存页面设置。最后 `QUIT` 的“放弃修改”选 Y。超时只终止脚本自己的子进程。不同语言、驱动或纸张列表先核对提示，见[试跑记录](../../09-Testing/T-004/attempts.txt)。

### CAXA 电子图板 2023 机械版

```powershell
$caxa = 'D:\CAXACAXA\caxacaxa\2023\Bin64\CDRAFT_M.exe'
& $py -X utf8 -B "$b/caxa.py" "$d/D002-15-1.dwg" "$w/caxa" $caxa *> "$w/caxa.log"
Get-Content "$w/caxa.log"
```

脚本发现同名进程记录会停下，包括尚未从进程表消失的退出记录。先用 `Get-Process` 及 `Get-CimInstance Win32_Process` 查看 PID、父进程、线程、句柄和退出状态。未确认归属时不要结束进程。脚本以副本路径启动程序，约在 5、15、30、60 秒枚举本进程可见窗口，尝试从运行对象表取得 `CaxaDraft.Document` 及 IDispatch，随后保留窗口。可在确认窗口是该副本后用下面命令再次探测。

```powershell
& $py -X utf8 -B -c "import sys; sys.path.insert(0, '$b'); import caxa; caxa.probe_document()"
```

下面是本次已获授权的界面步骤。新任务沿用脚本优先规则，须先说明脚本阻塞原因并获得该任务的界面操作许可。

1. 确认窗口对应 `pid.txt` 和 `$w/caxa/input.dwg`。若提示缺少 txt.shx，取消本次替换，重复出现时选“全部取消”，使用缺省字体。不要修改全局路径。
2. 在图形区全选，展开“特性”顶部的对象类型，记录总数和各类数量。选择“线性尺寸”读取共有属性，查看图层管理器，关闭而不修改。按[转录格式](../../09-Testing/T-004/caxa/native.json)写入本次 `$w/caxa/native.json`，使用实际读数，注明来源和 PID。
3. 取消选择。Ctrl+P 选择 Microsoft Print to PDF，A2 横向，极限图形 594×420 mm，自适应方向，显式 1∶1、居中、偏移 0，黑白打印，未选“文字作为填充”。预览后输出 `$w/caxa/A2.pdf`。先完成打印，再另存诊断文件。
4. 另存为 AutoCAD 2018 DXF 到 `$w/caxa/input.dxf`，保留默认选项。该转换会改变实体类型。不要保存或覆盖输入 DWG。确认没有其他文档后仅退出本次窗口，检查 Windows 应用程序日志事件 1000、1001 与本次 PID 的对应关系。

```powershell
Get-FileHash -LiteralPath "$d/D002-15-1.dwg","$w/autocad/input.dwg","$w/caxa/input.dwg"
& $py -X utf8 -B "$b/compare.py" "$d/run.log" $w "$w/new-tables"
foreach ($app in 'autocad','caxa') {
    & $py -X utf8 -B "$b/inspect_pdf.py" "$w/$app/A2.pdf" "$w/$app" "$r/regions.json"
}
```

## 比对边界

- [compare.py](compare.py) 以重开日志 `TEXT DIM` 的文字锚点查找唯一的线性 DIMENSION，XY 距离限 0.01 mm，测量值误差限 0.000001 mm。逐项检查标称、直径和配合代号、括号、图块显示文本、DIMTOL 及 DIMTP 和负 DIMTM。只支持本类日志已验证的偏差写法，遇到不认识的格式或多解时报错。数值相同的尺寸仍独立配对。
- 公差框按左右边中点与插入点匹配，核对数值、基准和 GDT 字符 g、i。跳动块的箭头需看图确认。注释块按插入点在文字框外扩 1 mm 范围内唯一匹配。空白折叠后比较，不判断排版。
- [inspect_pdf.py](inspect_pdf.py) 取页面矢量直线，不用 PNG 像素估算线宽。`regions.json` 的线段坐标为纸面左下角起算的毫米值，局部矩形以左上角为原点，依次给 x、y、宽、高。整页 203.2 dpi，局部 254 dpi。按两个端点的最大误差选取最近线段，端点限 0.4 mm，纸幅限 0.5 mm，比例相对差限 0.002。这些是本次取证容差，不是零件设计公差。
- 换图时从该图的回读记录、图幅和轮廓重新指定取样线段、局部区域和打印窗口。以上例子未验证多页、不同单位或任意比例。CAXA 逐值依据为另存 DXF，原生窗口仅提供类型计数和共有属性，不能从 DXF 反推原生对象仍可关联编辑。
