' ============================================================================
' A13 组 SolidWorks 2023 独立单件宏：06_低速级小齿轮_z25.SLDPRT
' 参数：m=4.0, z=25, d=100.0, da=108.0, df=90.0, b=84 mm, 轴孔 Phi48 H7
' 局部原点契约：齿轴线为 +Z，Z=0 为齿宽对称中面（世界 Z_center = 134.0 mm）
' ============================================================================
Option Explicit

Dim swApp As SldWorks.SldWorks
Dim swModel As SldWorks.ModelDoc2
Dim swFeatMgr As SldWorks.FeatureManager
Dim swSkMgr As SldWorks.SketchManager
Dim boolstatus As Boolean
Dim longstatus As Long, longwarnings As Long

Sub RunPart6()
    Set swApp = Application.SldWorks
    Dim tpl As String
    tpl = swApp.GetUserPreferenceStringValue(swUserPreferenceStringValue_e.swDefaultTemplatePart)
    Set swModel = swApp.NewDocument(tpl, 0, 0, 0)
    Set swFeatMgr = swModel.FeatureManager
    Set swSkMgr = swModel.SketchManager
    ' units are internal SI
    swSkMgr.AddToDB = True

    ' 1. 齿顶圆毛坯（两侧对称拉伸总宽 b = 84 mm）
    boolstatus = swModel.Extension.SelectByID2("前视基准面", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    If Not boolstatus Then boolstatus = swModel.Extension.SelectByID2("Front Plane", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    swSkMgr.InsertSketch True
    swSkMgr.CreateCircleByRadius 0#, 0#, 0#, 0.054000
    swSkMgr.InsertSketch True
    swFeatMgr.FeatureExtrusion2 True, False, False, 6, 0, 0.084000, 0#, False, False, False, False, 0#, 0#, False, False, False, False, True, True, True, 0, 0, False
    swModel.ClearSelection2 True

    ' 2. 切出第 1 个标准渐开线齿槽（贯穿全齿宽）
    boolstatus = swModel.Extension.SelectByID2("前视基准面", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    If Not boolstatus Then boolstatus = swModel.Extension.SelectByID2("Front Plane", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    swSkMgr.InsertSketch True
    swSkMgr.CreateLine 0.002156, 0.044948, 0#, 0.002251, 0.046931, 0#
    swSkMgr.CreateLine 0.002251, 0.046931, 0#, 0.002540, 0.048287, 0#
    swSkMgr.CreateLine 0.002540, 0.048287, 0#, 0.003024, 0.049631, 0#
    swSkMgr.CreateLine 0.003024, 0.049631, 0#, 0.003645, 0.050962, 0#
    swSkMgr.CreateLine 0.003645, 0.050962, 0#, 0.004382, 0.052278, 0#
    swSkMgr.CreateLine 0.004382, 0.052278, 0#, 0.005226, 0.053576, 0#
    swSkMgr.CreateLine 0.005226, 0.053576, 0#, 0.006170, 0.054854, 0#
    swSkMgr.CreateLine 0.006170, 0.054854, 0#, -0.006170, 0.054854, 0#
    swSkMgr.CreateLine -0.006170, 0.054854, 0#, -0.005226, 0.053576, 0#
    swSkMgr.CreateLine -0.005226, 0.053576, 0#, -0.004382, 0.052278, 0#
    swSkMgr.CreateLine -0.004382, 0.052278, 0#, -0.003645, 0.050962, 0#
    swSkMgr.CreateLine -0.003645, 0.050962, 0#, -0.003024, 0.049631, 0#
    swSkMgr.CreateLine -0.003024, 0.049631, 0#, -0.002540, 0.048287, 0#
    swSkMgr.CreateLine -0.002540, 0.048287, 0#, -0.002251, 0.046931, 0#
    swSkMgr.CreateLine -0.002251, 0.046931, 0#, -0.002156, 0.044948, 0#
    swSkMgr.CreateLine -0.002156, 0.044948, 0#, 0.002156, 0.044948, 0#
    swSkMgr.InsertSketch True
    Dim featToothCut As SldWorks.Feature
    Set featToothCut = swFeatMgr.FeatureCut4(False, False, False, 1, 1, 0.084000, 0.084000, False, False, False, False, 0#, 0#, False, False, False, False, False, True, True, True, True, False, 0, 0, False, False)
    swModel.ClearSelection2 True

    ' 3. 绕 Z 轴基准轴圆周阵列 25 个齿槽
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
    swFeatMgr.FeatureCircularPattern4 25, 6.28318530718, False, "NULL", False, True, False
    swModel.ClearSelection2 True

    ' 6. 中心轴孔 Phi48 H7 与轮毂键槽（b=14, t2=3.8 mm）
    boolstatus = swModel.Extension.SelectByID2("前视基准面", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    If Not boolstatus Then boolstatus = swModel.Extension.SelectByID2("Front Plane", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    swSkMgr.InsertSketch True
    swSkMgr.CreateCircleByRadius 0#, 0#, 0#, 0.024000
    swSkMgr.InsertSketch True
    swFeatMgr.FeatureCut4 False, False, False, 1, 1, 0.084000, 0.084000, False, False, False, False, 0#, 0#, False, False, False, False, False, True, True, True, True, False, 0, 0, False, False
    swModel.ClearSelection2 True

    boolstatus = swModel.Extension.SelectByID2("前视基准面", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    If Not boolstatus Then boolstatus = swModel.Extension.SelectByID2("Front Plane", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    swSkMgr.InsertSketch True
    swSkMgr.CreateCornerRectangle -0.007000, 0#, 0#, 0.007000, 0.027800, 0#
    swSkMgr.InsertSketch True
    swFeatMgr.FeatureCut4 False, False, False, 1, 1, 0.084000, 0.084000, False, False, False, False, 0#, 0#, False, False, False, False, False, True, True, True, True, False, 0, 0, False, False
    swModel.ClearSelection2 True

    swSkMgr.AddToDB = False
    swModel.ClearSelection2 True
    swModel.SetUserPreferenceToggle swDisplayPlanes, False
    swModel.SetUserPreferenceToggle swDisplayAxes, False
    swModel.ShowNamedView2 "*Isometric", 7
    swModel.ViewZoomtofit2
    Dim box As Variant, mp As Object, pd As Object, ff As Integer
    Set pd = swModel
    box = pd.GetPartBox(True)
    Set mp = swModel.Extension.CreateMassProperty
    ff = FreeFile
    Open "C:\Users\Lenovo\Documents\Codex\2026-12-18\new-chat-22\outputs\measurements.txt" For Append As #ff
    Print #ff, swModel.GetTitle & " | " & Format((box(3)-box(0))*1000,"0.000") & " x " & Format((box(4)-box(1))*1000,"0.000") & " x " & Format((box(5)-box(2))*1000,"0.000") & " | volume mm3=" & Format(mp.Volume*1000000000#, "0.000") & " | mass kg=" & Format(mp.Mass,"0.000")
    Close #ff
    swModel.ViewZoomtofit2
    Dim outDir As String: outDir = "C:\Users\Lenovo\Documents\Codex\2026-12-18\new-chat-22\outputs\"
    On Error Resume Next
    ' output directory exists
    MkDir outDir
    On Error GoTo 0
    Dim savePath As String: savePath = outDir & "06_低速级小齿轮_z25.SLDPRT"
    swModel.Extension.SaveAs savePath, 0, 1, Nothing, longstatus, longwarnings
    swModel.ShowNamedView2 "*Isometric", 7
    swModel.ViewZoomtofit2
    swModel.SaveAs3 outDir & "06_低速级小齿轮_z25.PNG", 0, 1
    swApp.CloseDoc swModel.GetTitle
End Sub
