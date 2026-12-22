' ============================================================================
' A13 组 SolidWorks 2023 独立单件宏：02_中间轴_II轴.SLDPRT
' 局部原点契约：轴线为 +Z 轴，Z=0 为轴左端面，总长 L = 238 mm
' 对应世界坐标：轴心 XY = [135.0, 0.0], Z_origin = -25 mm
' ============================================================================
Option Explicit

Dim swApp As SldWorks.SldWorks
Dim swModel As SldWorks.ModelDoc2
Dim swFeatMgr As SldWorks.FeatureManager
Dim swSkMgr As SldWorks.SketchManager
Dim boolstatus As Boolean
Dim longstatus As Long, longwarnings As Long

Sub RunPart2()
    Set swApp = Application.SldWorks
    Dim tpl As String
    tpl = swApp.GetUserPreferenceStringValue(swUserPreferenceStringValue_e.swDefaultTemplatePart)
    Set swModel = swApp.NewDocument(tpl, 0, 0, 0)
    Set swFeatMgr = swModel.FeatureManager
    Set swSkMgr = swModel.SketchManager
    ' units are internal SI
    swSkMgr.AddToDB = True

    ' --- 第 1 段：左轴承与套筒段 (Phi40 x 42 mm, Z=0..42) ---
    boolstatus = swModel.Extension.SelectByID2("前视基准面", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    If Not boolstatus Then boolstatus = swModel.Extension.SelectByID2("Front Plane", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    swSkMgr.InsertSketch True
    swSkMgr.CreateCircleByRadius 0#, 0#, 0#, 0.020000
    swSkMgr.InsertSketch True
    swFeatMgr.FeatureExtrusion2 True, False, False, 0, 0, 0.042000, 0#, False, False, False, False, 0#, 0#, False, False, False, False, True, True, True, 0, 0, False
    swModel.ClearSelection2 True

    ' --- 第 2 段：高速大齿轮安装段 (Phi48 x 60 mm, Z=42..102) ---
    boolstatus = swModel.Extension.SelectByID2("前视基准面", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    If Not boolstatus Then boolstatus = swModel.Extension.SelectByID2("Front Plane", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    Dim pln_2 As Object
    Set pln_2 = swFeatMgr.InsertRefPlane(8, 0.042000, 0, 0, 0, 0)
    pln_2.Select2 False, 0
    swSkMgr.InsertSketch True
    swSkMgr.CreateCircleByRadius 0#, 0#, 0#, 0.024000
    swSkMgr.InsertSketch True
    swFeatMgr.FeatureExtrusion2 True, False, False, 0, 0, 0.060000, 0#, False, False, False, False, 0#, 0#, False, False, False, False, True, True, True, 0, 0, False
    swModel.ClearSelection2 True

    ' --- 第 3 段：共用定位轴肩 (Phi56 x 15 mm, Z=102..117) ---
    boolstatus = swModel.Extension.SelectByID2("前视基准面", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    If Not boolstatus Then boolstatus = swModel.Extension.SelectByID2("Front Plane", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    Dim pln_3 As Object
    Set pln_3 = swFeatMgr.InsertRefPlane(8, 0.102000, 0, 0, 0, 0)
    pln_3.Select2 False, 0
    swSkMgr.InsertSketch True
    swSkMgr.CreateCircleByRadius 0#, 0#, 0#, 0.028000
    swSkMgr.InsertSketch True
    swFeatMgr.FeatureExtrusion2 True, False, False, 0, 0, 0.015000, 0#, False, False, False, False, 0#, 0#, False, False, False, False, True, True, True, 0, 0, False
    swModel.ClearSelection2 True

    ' --- 第 4 段：低速小齿轮安装段 (Phi48 x 82 mm, Z=117..199) ---
    boolstatus = swModel.Extension.SelectByID2("前视基准面", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    If Not boolstatus Then boolstatus = swModel.Extension.SelectByID2("Front Plane", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    Dim pln_4 As Object
    Set pln_4 = swFeatMgr.InsertRefPlane(8, 0.117000, 0, 0, 0, 0)
    pln_4.Select2 False, 0
    swSkMgr.InsertSketch True
    swSkMgr.CreateCircleByRadius 0#, 0#, 0#, 0.024000
    swSkMgr.InsertSketch True
    swFeatMgr.FeatureExtrusion2 True, False, False, 0, 0, 0.082000, 0#, False, False, False, False, 0#, 0#, False, False, False, False, True, True, True, 0, 0, False
    swModel.ClearSelection2 True

    ' --- 第 5 段：右套筒与轴承段 (Phi40 x 39 mm, Z=199..238) ---
    boolstatus = swModel.Extension.SelectByID2("前视基准面", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    If Not boolstatus Then boolstatus = swModel.Extension.SelectByID2("Front Plane", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    Dim pln_5 As Object
    Set pln_5 = swFeatMgr.InsertRefPlane(8, 0.199000, 0, 0, 0, 0)
    pln_5.Select2 False, 0
    swSkMgr.InsertSketch True
    swSkMgr.CreateCircleByRadius 0#, 0#, 0#, 0.020000
    swSkMgr.InsertSketch True
    swFeatMgr.FeatureExtrusion2 True, False, False, 0, 0, 0.039000, 0#, False, False, False, False, 0#, 0#, False, False, False, False, True, True, True, 0, 0, False
    swModel.ClearSelection2 True

    ' --- 键槽 1：中间轴-高速级大齿轮处 (14x9x50, t1=5.5 mm, Z_center=72.0) ---
    boolstatus = swModel.Extension.SelectByID2("上视基准面", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    If Not boolstatus Then boolstatus = swModel.Extension.SelectByID2("Top Plane", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    Dim kpln_1 As Object
    Set kpln_1 = swFeatMgr.InsertRefPlane(8, 0.024000, 0, 0, 0, 0)
    kpln_1.Select2 False, 0
    swSkMgr.InsertSketch True
    swSkMgr.CreateSketchSlot swSketchSlotCreationType_line, swSketchSlotLengthType_CenterCenter, 0.014000, 0#, -0.054000, 0#, 0#, -0.090000, 0#, 0#, 0#, 0#, 1, False
    swSkMgr.InsertSketch True
    swFeatMgr.FeatureCut4 True, False, False, 0, 0, 0.005500, 0#, False, False, False, False, 0#, 0#, False, False, False, False, False, True, True, True, True, False, 0, 0, False, False
    swModel.ClearSelection2 True

    ' --- 键槽 2：中间轴-低速级小齿轮处 (14x9x70, t1=5.5 mm, Z_center=158.0) ---
    boolstatus = swModel.Extension.SelectByID2("上视基准面", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    If Not boolstatus Then boolstatus = swModel.Extension.SelectByID2("Top Plane", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    Dim kpln_2 As Object
    Set kpln_2 = swFeatMgr.InsertRefPlane(8, 0.024000, 0, 0, 0, 0)
    kpln_2.Select2 False, 0
    swSkMgr.InsertSketch True
    swSkMgr.CreateSketchSlot swSketchSlotCreationType_line, swSketchSlotLengthType_CenterCenter, 0.014000, 0#, -0.130000, 0#, 0#, -0.186000, 0#, 0#, 0#, 0#, 1, False
    swSkMgr.InsertSketch True
    swFeatMgr.FeatureCut4 True, False, False, 0, 0, 0.005500, 0#, False, False, False, False, 0#, 0#, False, False, False, False, False, True, True, True, True, False, 0, 0, False, False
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
    Dim savePath As String: savePath = outDir & "02_中间轴_II轴.SLDPRT"
    swModel.Extension.SaveAs savePath, 0, 1, Nothing, longstatus, longwarnings
    swModel.ShowNamedView2 "*Isometric", 7
    swModel.ViewZoomtofit2
    swModel.SaveAs3 outDir & "02_中间轴_II轴.PNG", 0, 1
    swApp.CloseDoc swModel.GetTitle
End Sub
