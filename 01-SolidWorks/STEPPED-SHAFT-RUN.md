# SolidWorks 2023 阶梯轴命令行复现

从仓库根目录运行。需要同一 Windows 用户会话中的 SolidWorks 2023（已验证 SP5.0、revision 31.5.0）和 64 位 Windows PowerShell 5.1。脚本从已注册的 2023 COM 服务器定位互操作程序集，采用 SolidWorks 默认零件模板；也可添加 `-TemplatePath '绝对路径.prtdot'` 指定空零件模板。模板须包含位于全局 XY 的参考面。输出目录每次使用新名称。

```powershell
$golden = '01-SolidWorks/examples/stepped-shaft-5-step.json'
$out = '08-Projects/D002-API闭环/shaft-test'
powershell.exe -NoProfile -STA -File '01-SolidWorks/build-stepped-shaft.ps1' -InputJson $golden -OutputDirectory "$out/repro-positive-01"
$LASTEXITCODE
```

退出 0 为通过。目录内有 SLDPRT、`readback.json` 和 `run.log`。轴线为全局 X，左端面中心在原点。草图创建时使用 `AddToDB`，随后恢复原值。脚本只关闭自己创建并确认归属的零件。重新打开使用只读模式，从圆柱面半径和相邻端面/肩面的平面位置取尺寸，从质量属性取体积。尺寸公差 0.001 mm，体积公差 0.001 mm³。

预期 1 个实体，总长 180 mm，最大直径 40 mm，体积 141764.368493 mm³。左到右为 Ø25×30、Ø30×35、Ø40×50、Ø30×35、Ø25×30 mm。适用于连续、相邻直径不同的无倒角/圆角实心圆柱阶梯。模型尺寸来自 `-InputJson` 的段和半剖面，验收默认使用同一文件，可用 `-ExpectedJson` 指定独立预期。

```powershell
$changed = "$out/changed-segment.json"
powershell.exe -NoProfile -STA -File '01-SolidWorks/build-stepped-shaft.ps1' -InputJson $changed -ExpectedJson $golden -OutputDirectory "$out/repro-negative-01"
$LASTEXITCODE
```

反向测试文件只改变第 2 段直径和两个对应轮廓半径。脚本应该生成 Ø32×35 mm 的第 2 段，按原金样核对时应返回 2（`mismatch`），报告第 2 段直径及体积不符。退出 1 表示输入或运行错误，保留该次记录并检查 `run.log`。反向用例沿用副本中的原始派生体积，验收值明确取独立金样。

共享实现已入库，Codex 已有两次实机结果（正向通过及反向拒绝）。ChatGPT Work 待按同一说明在本地会话独立执行。整体为 **PARTIAL — ENTRYPOINT PARITY PENDING**。此处覆盖零件几何，工程图与制造放行另行验收。

API 对照：[FeatureRevolve2 参数和选择标记](https://help.solidworks.com/2021/English/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeatureManager~FeatureRevolve2.html)（另对照 2023 本机 interop 签名）、[AddToDB](https://help.solidworks.com/2023/English/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.ISketchManager~CreateCircle.html)、[CylinderParams](https://help.solidworks.com/2022/English/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.ISurface~CylinderParams.html)、[平面参数示例](https://help.solidworks.com/2023/English/api/sldworksapi/get_normal_of_planar_surface_example_vb.htm)、[OpenDoc6](https://help.solidworks.com/2023/English/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.ISldWorks~OpenDoc6.html)。
