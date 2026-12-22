# SolidWorks 2023 阶梯轴工程图

从仓库根目录运行，使用 64 位 Windows PowerShell 5.1 和 SolidWorks 2023。传入本机安装的 GB 零件图模板（实测 `gb_a3.drwdot`），为每一次运行使用新目录。输入原生零件由 [阶梯轴建模流程](STEPPED-SHAFT-RUN.md) 生成。脚本复制输入零件并只读打开副本，关闭本次创建的文档。

```powershell
$shaft = '08-Projects/D002-API闭环/shaft-test'
$template = '<本机 GB A3 图纸模板路径>'
$title = '08-Projects/D002-API闭环/drawing-test/title-original.json'
powershell.exe -NoProfile -STA -File '01-SolidWorks/build-stepped-shaft-drawing.ps1' `
  -Part "$shaft/positive-03/SteppedShaft-positive-03.SLDPRT" `
  -ExpectedJson '01-SolidWorks/examples/stepped-shaft-5-step.json' `
  -Template $template -TitleJson $title -OutputDirectory '08-Projects/D002-API闭环/drawing-test/repro-original'
```

改径复测使用 `shaft-test/negative-01/SteppedShaft-negative-01.SLDPRT` 及 `shaft-test/changed-segment.json`，输出到另一个新目录。尺寸从视图中模型的边生成，JSON 仅用于验证。轴向段长由各段轮廓边给出，最后一段略去。总长关联两个端缘。直径由相对轮廓或投影圆缘高度给出，`⌀` 是尺寸前缀，数值保持由几何驱动。

重开 SLDDRW 后核对参考模型、第一角投影、标题栏材料与用途说明，并逐项检查关联、显示真实尺寸和数值。通过后导出 PDF、DWG。可使用已安装的 PyMuPDF 运行 `python 01-SolidWorks/verify-stepped-shaft-drawing-pdf.py <PDF> <readback.json>` 核对 PDF 页幅及尺寸文字框。DWG 实测使用 AutoCAD 2023 Core Console 打开，从 DIMENSION 实体的定义点沿标注方向计算真实距离。

[D002 工程图验收与局限](../08-Projects/D002-API闭环/drawing-test/operation-log.md)

采用 [GB/T 4458.1-2002 视图](https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=1B3AE836354647D640A592D775EDB683) 和 [GB/T 4458.4-2003 尺寸注法](https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=08588A5F3FE19F16B9EE8D5D87E064D5) 作为出图依据。调用对照 [CreateDrawViewFromModelView3](https://help.solidworks.com/2023/English/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IDrawingDoc~CreateDrawViewFromModelView3.html)、[视图中的可见模型实体](https://help.solidworks.com/2023/English/api/sldworksapi/Get_Visible_Components_and_Entites_in_a_Drawing_View_Example_CSharp.htm)、[SetProperties2](https://help.solidworks.com/2023/English/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.ISheet~SetProperties2.html) 和 [覆盖值标志](https://help.solidworks.com/2023/English/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IDisplayDimension~GetOverrideValue.html)。

出图时，名称、代号、材料、图面说明来自 -TitleJson。改径例使用 title-changed.json。原生 PDF 和 DWG 的标称线宽分别为轮廓 0.50 mm、尺寸线／尺寸界线／中心线 0.25 mm。对 SolidWorks 导出的 DWG 运行 plot-shaft-dwg.ps1，传入 -CoreConsole、-Dwg 及本机的 ISO full bleed A3 -Media 名称，生成国标 SHX 字体的 -gb.dwg 和 Core Console 打印 PDF。用 PDF 校验脚本的 --core-plot 参数核对打印线宽。详见 [线宽与字体复核](../08-Projects/D002-API闭环/drawing-test/weight-revision.md)。
