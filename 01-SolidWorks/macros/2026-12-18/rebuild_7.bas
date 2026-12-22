' ============================================================================
' A13 组 SolidWorks 2023 独立单件宏：07_低速级大齿轮_z56.SLDPRT
' 参数：m=4.0, z=56, d=224.0, da=232.0, df=214.0, b=78 mm, 轴孔 Phi55 H7
' 局部原点契约：齿轴线为 +Z，Z=0 为齿宽对称中面（世界 Z_center = 134.0 mm）
' ============================================================================
Option Explicit

Dim swApp As SldWorks.SldWorks
Dim swModel As SldWorks.ModelDoc2
Dim swFeatMgr As SldWorks.FeatureManager
Dim swSkMgr As SldWorks.SketchManager
Dim repairCut As SldWorks.Feature
Dim boolstatus As Boolean
Dim longstatus As Long, longwarnings As Long

Sub RebuildPart7()
    Set swApp = Application.SldWorks
    Dim tpl As String
    tpl = swApp.GetUserPreferenceStringValue(swUserPreferenceStringValue_e.swDefaultTemplatePart)
    Set swModel = swApp.NewDocument(tpl, 0, 0, 0)
    Set swFeatMgr = swModel.FeatureManager
    Set swSkMgr = swModel.SketchManager
    ' units are internal SI
    swSkMgr.AddToDB = True

    ' 1. 齿顶圆毛坯（两侧对称拉伸总宽 b = 78 mm）
    boolstatus = swModel.Extension.SelectByID2("前视基准面", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    If Not boolstatus Then boolstatus = swModel.Extension.SelectByID2("Front Plane", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    swSkMgr.InsertSketch True
    swSkMgr.CreateCircleByRadius 0#, 0#, 0#, 0.116000
    swSkMgr.InsertSketch True
    swFeatMgr.FeatureExtrusion2 True, False, False, 6, 0, 0.078000, 0#, False, False, False, False, 0#, 0#, False, False, False, False, True, True, True, 0, 0, False
    swModel.ClearSelection2 True

    ' 2. 切出第 1 个标准渐开线齿槽（贯穿全齿宽）
    boolstatus = swModel.Extension.SelectByID2("前视基准面", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    If Not boolstatus Then boolstatus = swModel.Extension.SelectByID2("Front Plane", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    swSkMgr.InsertSketch True
    swSkMgr.CreateLine 0.001622, 0.106988, 0#, 0.002029, 0.108681, 0#
    swSkMgr.CreateLine 0.002029, 0.108681, 0#, 0.002555, 0.110370, 0#
    swSkMgr.CreateLine 0.002555, 0.110370, 0#, 0.003181, 0.112055, 0#
    swSkMgr.CreateLine 0.003181, 0.112055, 0#, 0.003895, 0.113733, 0#
    swSkMgr.CreateLine 0.003895, 0.113733, 0#, 0.004693, 0.115405, 0#
    swSkMgr.CreateLine 0.004693, 0.115405, 0#, 0.005568, 0.117068, 0#
    swSkMgr.CreateLine 0.005568, 0.117068, 0#, -0.005568, 0.117068, 0#
    swSkMgr.CreateLine -0.005568, 0.117068, 0#, -0.004693, 0.115405, 0#
    swSkMgr.CreateLine -0.004693, 0.115405, 0#, -0.003895, 0.113733, 0#
    swSkMgr.CreateLine -0.003895, 0.113733, 0#, -0.003181, 0.112055, 0#
    swSkMgr.CreateLine -0.003181, 0.112055, 0#, -0.002555, 0.110370, 0#
    swSkMgr.CreateLine -0.002555, 0.110370, 0#, -0.002029, 0.108681, 0#
    swSkMgr.CreateLine -0.002029, 0.108681, 0#, -0.001622, 0.106988, 0#
    swSkMgr.CreateLine -0.001622, 0.106988, 0#, 0.001622, 0.106988, 0#
    swSkMgr.InsertSketch True
    Dim featToothCut As SldWorks.Feature
    Set featToothCut = swFeatMgr.FeatureCut4(False, False, False, 1, 1, 0.078000, 0.078000, False, False, False, False, 0#, 0#, False, False, False, False, False, True, True, True, True, False, 0, 0, False, False)
    swModel.ClearSelection2 True

    ' 3. 绕 Z 轴基准轴圆周阵列 56 个齿槽
    boolstatus = swModel.Extension.SelectByID2("前视基准面", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    If Not boolstatus Then boolstatus = swModel.Extension.SelectByID2("Front Plane", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    boolstatus = swModel.Extension.SelectByID2("上视基准面", "PLANE", 0, 0, 0, True, 0, Nothing, 0)
    If Not boolstatus Then boolstatus = swModel.Extension.SelectByID2("Top Plane", "PLANE", 0, 0, 0, True, 0, Nothing, 0)
    ' 用右视+上视交线建 Z 轴
    swModel.ClearSelection2 True
    boolstatus = swModel.Extension.SelectByID2("右视基准面", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    If Not boolstatus Then boolstatus = swModel.Extension.SelectByID2("Right Plane", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    boolstatus = swModel.Extension.SelectByID2("上视基准面", "PLANE", 0, 0, 0, True, 0, Nothing, 0)
    If Not boolstatus Then boolstatus = swModel.Extension.SelectByID2("Top Plane", "PLANE", 0, 0, 0, True, 0, Nothing, 0)
    swModel.InsertAxis2 True
    swModel.ClearSelection2 True
    featToothCut.Select2 False, 4
    boolstatus = swModel.Extension.SelectByID2("基准轴1", "AXIS", 0, 0, 0, True, 1, Nothing, 0)
    If Not boolstatus Then boolstatus = swModel.Extension.SelectByID2("Axis1", "AXIS", 0, 0, 0, True, 1, Nothing, 0)
    swFeatMgr.FeatureCircularPattern4 56, 6.28318530718, False, "NULL", False, True, False
    swModel.ClearSelection2 True

    ' 4. 腹板式双侧凹槽（轮毂 Phi90.0, 轮缘内径 Phi188.0, 腹板厚 c=22.0 mm）
    boolstatus = swModel.Extension.SelectByID2("前视基准面", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    If Not boolstatus Then boolstatus = swModel.Extension.SelectByID2("Front Plane", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    Dim wpln1 As Object
    Set wpln1 = swFeatMgr.InsertRefPlane(8, 0.039000, 0, 0, 0, 0)
    wpln1.Select2 False, 0
    swSkMgr.InsertSketch True
    swSkMgr.CreateCircleByRadius 0#, 0#, 0#, 0.094000
    swSkMgr.CreateCircleByRadius 0#, 0#, 0#, 0.045000
    swSkMgr.InsertSketch True
    Set repairCut = swFeatMgr.FeatureCut4(True, False, False, 0, 0, 0.028000, 0#, False, False, False, False, 0#, 0#, False, False, False, False, False, True, True, True, True, False, 0, 0, False, False)
    If repairCut Is Nothing Then MsgBox "Corrected cut failed: web1" : Exit Sub
    swModel.ClearSelection2 True

    boolstatus = swModel.Extension.SelectByID2("前视基准面", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    If Not boolstatus Then boolstatus = swModel.Extension.SelectByID2("Front Plane", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    Dim wpln2 As Object
    Set wpln2 = swFeatMgr.InsertRefPlane(8 + 256, 0.039000, 0, 0, 0, 0)
    wpln2.Select2 False, 0
    swSkMgr.InsertSketch True
    swSkMgr.CreateCircleByRadius 0#, 0#, 0#, 0.094000
    swSkMgr.CreateCircleByRadius 0#, 0#, 0#, 0.045000
    swSkMgr.InsertSketch True
    Set repairCut = swFeatMgr.FeatureCut4(True, False, True, 0, 0, 0.028000, 0#, False, False, False, False, 0#, 0#, False, False, False, False, False, True, True, True, True, False, 0, 0, False, False)
    If repairCut Is Nothing Then MsgBox "Corrected cut failed: web2" : Exit Sub
    swModel.ClearSelection2 True

    ' 5. 6 个均布减重孔（分布圆 Phi139.0, 孔径 Phi30.0 mm）
    boolstatus = swModel.Extension.SelectByID2("前视基准面", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    If Not boolstatus Then boolstatus = swModel.Extension.SelectByID2("Front Plane", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    swSkMgr.InsertSketch True
    swSkMgr.CreateCircleByRadius 0.069500, 0.000000, 0#, 0.015000
    swSkMgr.CreateCircleByRadius 0.034750, 0.060189, 0#, 0.015000
    swSkMgr.CreateCircleByRadius -0.034750, 0.060189, 0#, 0.015000
    swSkMgr.CreateCircleByRadius -0.069500, 0.000000, 0#, 0.015000
    swSkMgr.CreateCircleByRadius -0.034750, -0.060189, 0#, 0.015000
    swSkMgr.CreateCircleByRadius 0.034750, -0.060189, 0#, 0.015000
    swSkMgr.InsertSketch True
    swFeatMgr.FeatureCut4 False, False, False, 1, 1, 0.078000, 0.078000, False, False, False, False, 0#, 0#, False, False, False, False, False, True, True, True, True, False, 0, 0, False, False
    swModel.ClearSelection2 True

    ' 6. 中心轴孔 Phi55 H7 与轮毂键槽（b=16, t2=4.3 mm）
    boolstatus = swModel.Extension.SelectByID2("前视基准面", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    If Not boolstatus Then boolstatus = swModel.Extension.SelectByID2("Front Plane", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    swSkMgr.InsertSketch True
    swSkMgr.CreateCircleByRadius 0#, 0#, 0#, 0.027500
    swSkMgr.InsertSketch True
    swFeatMgr.FeatureCut4 False, False, False, 1, 1, 0.078000, 0.078000, False, False, False, False, 0#, 0#, False, False, False, False, False, True, True, True, True, False, 0, 0, False, False
    swModel.ClearSelection2 True

    boolstatus = swModel.Extension.SelectByID2("前视基准面", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    If Not boolstatus Then boolstatus = swModel.Extension.SelectByID2("Front Plane", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    swSkMgr.InsertSketch True
    swSkMgr.CreateCornerRectangle -0.008000, 0#, 0#, 0.008000, 0.031800, 0#
    swSkMgr.InsertSketch True
    swFeatMgr.FeatureCut4 False, False, False, 1, 1, 0.078000, 0.078000, False, False, False, False, 0#, 0#, False, False, False, False, False, True, True, True, True, False, 0, 0, False, False
    swModel.ClearSelection2 True

    swSkMgr.AddToDB = False
    swModel.ClearSelection2 True
    swModel.SetUserPreferenceToggle swDisplayPlanes, False
    swModel.SetUserPreferenceToggle swDisplayAxes, False
    swModel.ShowNamedView2 "*Isometric", 7
    swModel.ViewZoomtofit2
    Dim box As Variant, mp As Object, pd As Object, ff As Integer
    Set pd = swModel
    Dim solidBodies As Variant: solidBodies = pd.GetBodies2(0, True)
    box = pd.GetPartBox(True)
    Set mp = swModel.Extension.CreateMassProperty
    ff = FreeFile
    Open "C:\Users\Lenovo\Documents\Codex\2026-12-18\new-chat-22\outputs\corrected_measurements.txt" For Append As #ff
    Print #ff, swModel.GetTitle & " | " & Format((box(3)-box(0))*1000,"0.000") & " x " & Format((box(4)-box(1))*1000,"0.000") & " x " & Format((box(5)-box(2))*1000,"0.000") & " | volume mm3=" & Format(mp.Volume*1000000000#, "0.000") & " | mass kg=" & Format(mp.Mass,"0.000")
    Print #ff, "part=7 ; bodies=" & (UBound(solidBodies)-LBound(solidBodies)+1) & " ; zmin=" & Format(box(2)*1000,"0.000") & " ; zmax=" & Format(box(5)*1000,"0.000")
    Close #ff
    swModel.ViewZoomtofit2
    Dim outDir As String: outDir = "C:\Users\Lenovo\Documents\Codex\2026-12-18\new-chat-22\outputs\"
    On Error Resume Next
    ' output directory exists
    MkDir outDir
    On Error GoTo 0
    Dim savePath As String: savePath = outDir & "07_低速级大齿轮_z56.SLDPRT"
    swModel.Extension.SaveAs savePath, 0, 1, Nothing, longstatus, longwarnings
    swModel.ShowNamedView2 "*Isometric", 7
    swModel.ViewZoomtofit2
    swModel.SaveAs3 outDir & "07_低速级大齿轮_z56.PNG", 0, 1
    swApp.CloseDoc swModel.GetTitle
End Sub
