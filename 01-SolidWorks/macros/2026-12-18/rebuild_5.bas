' ============================================================================
' A13 组 SolidWorks 2023 独立单件宏：05_高速级大齿轮_z67.SLDPRT
' 参数：m=3.0, z=67, d=201.0, da=207.0, df=193.5, b=62 mm, 轴孔 Phi48 H7
' 局部原点契约：齿轴线为 +Z，Z=0 为齿宽对称中面（世界 Z_center = 46.0 mm）
' ============================================================================
Option Explicit

Dim swApp As SldWorks.SldWorks
Dim swModel As SldWorks.ModelDoc2
Dim swFeatMgr As SldWorks.FeatureManager
Dim swSkMgr As SldWorks.SketchManager
Dim repairCut As SldWorks.Feature
Dim boolstatus As Boolean
Dim longstatus As Long, longwarnings As Long

Sub RebuildPart5()
    Set swApp = Application.SldWorks
    Dim tpl As String
    tpl = swApp.GetUserPreferenceStringValue(swUserPreferenceStringValue_e.swDefaultTemplatePart)
    Set swModel = swApp.NewDocument(tpl, 0, 0, 0)
    Set swFeatMgr = swModel.FeatureManager
    Set swSkMgr = swModel.SketchManager
    ' units are internal SI
    swSkMgr.AddToDB = True

    ' 1. 齿顶圆毛坯（两侧对称拉伸总宽 b = 62 mm）
    boolstatus = swModel.Extension.SelectByID2("前视基准面", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    If Not boolstatus Then boolstatus = swModel.Extension.SelectByID2("Front Plane", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    swSkMgr.InsertSketch True
    swSkMgr.CreateCircleByRadius 0#, 0#, 0#, 0.103500
    swSkMgr.InsertSketch True
    swFeatMgr.FeatureExtrusion2 True, False, False, 6, 0, 0.062000, 0#, False, False, False, False, 0#, 0#, False, False, False, False, True, True, True, 0, 0, False
    swModel.ClearSelection2 True

    ' 2. 切出第 1 个标准渐开线齿槽（贯穿全齿宽）
    boolstatus = swModel.Extension.SelectByID2("前视基准面", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    If Not boolstatus Then boolstatus = swModel.Extension.SelectByID2("Front Plane", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    swSkMgr.InsertSketch True
    swSkMgr.CreateLine 0.001172, 0.096743, 0#, 0.001510, 0.098013, 0#
    swSkMgr.CreateLine 0.001510, 0.098013, 0#, 0.001917, 0.099281, 0#
    swSkMgr.CreateLine 0.001917, 0.099281, 0#, 0.002385, 0.100547, 0#
    swSkMgr.CreateLine 0.002385, 0.100547, 0#, 0.002910, 0.101808, 0#
    swSkMgr.CreateLine 0.002910, 0.101808, 0#, 0.003486, 0.103066, 0#
    swSkMgr.CreateLine 0.003486, 0.103066, 0#, 0.004113, 0.104319, 0#
    swSkMgr.CreateLine 0.004113, 0.104319, 0#, -0.004113, 0.104319, 0#
    swSkMgr.CreateLine -0.004113, 0.104319, 0#, -0.003486, 0.103066, 0#
    swSkMgr.CreateLine -0.003486, 0.103066, 0#, -0.002910, 0.101808, 0#
    swSkMgr.CreateLine -0.002910, 0.101808, 0#, -0.002385, 0.100547, 0#
    swSkMgr.CreateLine -0.002385, 0.100547, 0#, -0.001917, 0.099281, 0#
    swSkMgr.CreateLine -0.001917, 0.099281, 0#, -0.001510, 0.098013, 0#
    swSkMgr.CreateLine -0.001510, 0.098013, 0#, -0.001172, 0.096743, 0#
    swSkMgr.CreateLine -0.001172, 0.096743, 0#, 0.001172, 0.096743, 0#
    swSkMgr.InsertSketch True
    Dim featToothCut As SldWorks.Feature
    Set featToothCut = swFeatMgr.FeatureCut4(False, False, False, 1, 1, 0.062000, 0.062000, False, False, False, False, 0#, 0#, False, False, False, False, False, True, True, True, True, False, 0, 0, False, False)
    swModel.ClearSelection2 True

    ' 3. 绕 Z 轴基准轴圆周阵列 67 个齿槽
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
    swFeatMgr.FeatureCircularPattern4 67, 6.28318530718, False, "NULL", False, True, False
    swModel.ClearSelection2 True

    ' 4. 腹板式双侧凹槽（轮毂 Phi78.0, 轮缘内径 Phi172.0, 腹板厚 c=18.0 mm）
    boolstatus = swModel.Extension.SelectByID2("前视基准面", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    If Not boolstatus Then boolstatus = swModel.Extension.SelectByID2("Front Plane", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    Dim wpln1 As Object
    Set wpln1 = swFeatMgr.InsertRefPlane(8, 0.031000, 0, 0, 0, 0)
    wpln1.Select2 False, 0
    swSkMgr.InsertSketch True
    swSkMgr.CreateCircleByRadius 0#, 0#, 0#, 0.086000
    swSkMgr.CreateCircleByRadius 0#, 0#, 0#, 0.039000
    swSkMgr.InsertSketch True
    Set repairCut = swFeatMgr.FeatureCut4(True, False, False, 0, 0, 0.022000, 0#, False, False, False, False, 0#, 0#, False, False, False, False, False, True, True, True, True, False, 0, 0, False, False)
    If repairCut Is Nothing Then MsgBox "Corrected cut failed: web1" : Exit Sub
    swModel.ClearSelection2 True

    boolstatus = swModel.Extension.SelectByID2("前视基准面", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    If Not boolstatus Then boolstatus = swModel.Extension.SelectByID2("Front Plane", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    Dim wpln2 As Object
    Set wpln2 = swFeatMgr.InsertRefPlane(8 + 256, 0.031000, 0, 0, 0, 0)
    wpln2.Select2 False, 0
    swSkMgr.InsertSketch True
    swSkMgr.CreateCircleByRadius 0#, 0#, 0#, 0.086000
    swSkMgr.CreateCircleByRadius 0#, 0#, 0#, 0.039000
    swSkMgr.InsertSketch True
    Set repairCut = swFeatMgr.FeatureCut4(True, False, True, 0, 0, 0.022000, 0#, False, False, False, False, 0#, 0#, False, False, False, False, False, True, True, True, True, False, 0, 0, False, False)
    If repairCut Is Nothing Then MsgBox "Corrected cut failed: web2" : Exit Sub
    swModel.ClearSelection2 True

    ' 5. 6 个均布减重孔（分布圆 Phi125.0, 孔径 Phi26.0 mm）
    boolstatus = swModel.Extension.SelectByID2("前视基准面", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    If Not boolstatus Then boolstatus = swModel.Extension.SelectByID2("Front Plane", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    swSkMgr.InsertSketch True
    swSkMgr.CreateCircleByRadius 0.062500, 0.000000, 0#, 0.013000
    swSkMgr.CreateCircleByRadius 0.031250, 0.054127, 0#, 0.013000
    swSkMgr.CreateCircleByRadius -0.031250, 0.054127, 0#, 0.013000
    swSkMgr.CreateCircleByRadius -0.062500, 0.000000, 0#, 0.013000
    swSkMgr.CreateCircleByRadius -0.031250, -0.054127, 0#, 0.013000
    swSkMgr.CreateCircleByRadius 0.031250, -0.054127, 0#, 0.013000
    swSkMgr.InsertSketch True
    swFeatMgr.FeatureCut4 False, False, False, 1, 1, 0.062000, 0.062000, False, False, False, False, 0#, 0#, False, False, False, False, False, True, True, True, True, False, 0, 0, False, False
    swModel.ClearSelection2 True

    ' 6. 中心轴孔 Phi48 H7 与轮毂键槽（b=14, t2=3.8 mm）
    boolstatus = swModel.Extension.SelectByID2("前视基准面", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    If Not boolstatus Then boolstatus = swModel.Extension.SelectByID2("Front Plane", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    swSkMgr.InsertSketch True
    swSkMgr.CreateCircleByRadius 0#, 0#, 0#, 0.024000
    swSkMgr.InsertSketch True
    swFeatMgr.FeatureCut4 False, False, False, 1, 1, 0.062000, 0.062000, False, False, False, False, 0#, 0#, False, False, False, False, False, True, True, True, True, False, 0, 0, False, False
    swModel.ClearSelection2 True

    boolstatus = swModel.Extension.SelectByID2("前视基准面", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    If Not boolstatus Then boolstatus = swModel.Extension.SelectByID2("Front Plane", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    swSkMgr.InsertSketch True
    swSkMgr.CreateCornerRectangle -0.007000, 0#, 0#, 0.007000, 0.027800, 0#
    swSkMgr.InsertSketch True
    swFeatMgr.FeatureCut4 False, False, False, 1, 1, 0.062000, 0.062000, False, False, False, False, 0#, 0#, False, False, False, False, False, True, True, True, True, False, 0, 0, False, False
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
    Print #ff, "part=5 ; bodies=" & (UBound(solidBodies)-LBound(solidBodies)+1) & " ; zmin=" & Format(box(2)*1000,"0.000") & " ; zmax=" & Format(box(5)*1000,"0.000")
    Close #ff
    swModel.ViewZoomtofit2
    Dim outDir As String: outDir = "C:\Users\Lenovo\Documents\Codex\2026-12-18\new-chat-22\outputs\"
    On Error Resume Next
    ' output directory exists
    MkDir outDir
    On Error GoTo 0
    Dim savePath As String: savePath = outDir & "05_高速级大齿轮_z67.SLDPRT"
    swModel.Extension.SaveAs savePath, 0, 1, Nothing, longstatus, longwarnings
    swModel.ShowNamedView2 "*Isometric", 7
    swModel.ViewZoomtofit2
    swModel.SaveAs3 outDir & "05_高速级大齿轮_z67.PNG", 0, 1
    swApp.CloseDoc swModel.GetTitle
End Sub
