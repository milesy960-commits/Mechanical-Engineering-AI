' ============================================================================
' A13 组 SolidWorks 2023 独立单件宏：03_低速轴_III轴.SLDPRT
' 局部原点契约：轴线为 +Z 轴，Z=0 为轴左端面，总长 L = 386 mm
' 对应世界坐标：轴心 XY = [297.0, 0.0], Z_origin = -29 mm
' ============================================================================
Option Explicit

Dim swApp As SldWorks.SldWorks
Dim swModel As SldWorks.ModelDoc2
Dim swFeatMgr As SldWorks.FeatureManager
Dim swSkMgr As SldWorks.SketchManager
Dim repairCut As SldWorks.Feature
Dim boolstatus As Boolean
Dim longstatus As Long, longwarnings As Long

Sub RebuildPart3()
    Set swApp = Application.SldWorks
    Dim tpl As String
    tpl = swApp.GetUserPreferenceStringValue(swUserPreferenceStringValue_e.swDefaultTemplatePart)
    Set swModel = swApp.NewDocument(tpl, 0, 0, 0)
    Set swFeatMgr = swModel.FeatureManager
    Set swSkMgr = swModel.SketchManager
    ' units are internal SI
    swSkMgr.AddToDB = True

    ' --- 第 1 段：左轴承安装段 (Phi50 x 35 mm, Z=0..35) ---
    boolstatus = swModel.Extension.SelectByID2("前视基准面", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    If Not boolstatus Then boolstatus = swModel.Extension.SelectByID2("Front Plane", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    swSkMgr.InsertSketch True
    swSkMgr.CreateCircleByRadius 0#, 0#, 0#, 0.025000
    swSkMgr.InsertSketch True
    swFeatMgr.FeatureExtrusion2 True, False, False, 0, 0, 0.035000, 0#, False, False, False, False, 0#, 0#, False, False, False, False, True, True, True, 0, 0, False
    swModel.ClearSelection2 True

    ' --- 第 2 段：定位轴肩与光轴段 (Phi62 x 89 mm, Z=35..124) ---
    boolstatus = swModel.Extension.SelectByID2("前视基准面", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    If Not boolstatus Then boolstatus = swModel.Extension.SelectByID2("Front Plane", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    Dim pln_2 As Object
    Set pln_2 = swFeatMgr.InsertRefPlane(8, 0.035000, 0, 0, 0, 0)
    pln_2.Select2 False, 0
    swSkMgr.InsertSketch True
    swSkMgr.CreateCircleByRadius 0#, 0#, 0#, 0.031000
    swSkMgr.InsertSketch True
    swFeatMgr.FeatureExtrusion2 True, False, False, 0, 0, 0.089000, 0#, False, False, False, False, 0#, 0#, False, False, False, False, True, True, True, 0, 0, False
    swModel.ClearSelection2 True

    ' --- 第 3 段：低速大齿轮安装段 (Phi55 x 76 mm, Z=124..200) ---
    boolstatus = swModel.Extension.SelectByID2("前视基准面", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    If Not boolstatus Then boolstatus = swModel.Extension.SelectByID2("Front Plane", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    Dim pln_3 As Object
    Set pln_3 = swFeatMgr.InsertRefPlane(8, 0.124000, 0, 0, 0, 0)
    pln_3.Select2 False, 0
    swSkMgr.InsertSketch True
    swSkMgr.CreateCircleByRadius 0#, 0#, 0#, 0.027500
    swSkMgr.InsertSketch True
    swFeatMgr.FeatureExtrusion2 True, False, False, 0, 0, 0.076000, 0#, False, False, False, False, 0#, 0#, False, False, False, False, True, True, True, 0, 0, False
    swModel.ClearSelection2 True

    ' --- 第 4 段：右套筒与轴承段 (Phi50 x 44 mm, Z=200..244) ---
    boolstatus = swModel.Extension.SelectByID2("前视基准面", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    If Not boolstatus Then boolstatus = swModel.Extension.SelectByID2("Front Plane", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    Dim pln_4 As Object
    Set pln_4 = swFeatMgr.InsertRefPlane(8, 0.200000, 0, 0, 0, 0)
    pln_4.Select2 False, 0
    swSkMgr.InsertSketch True
    swSkMgr.CreateCircleByRadius 0#, 0#, 0#, 0.025000
    swSkMgr.InsertSketch True
    swFeatMgr.FeatureExtrusion2 True, False, False, 0, 0, 0.044000, 0#, False, False, False, False, 0#, 0#, False, False, False, False, True, True, True, 0, 0, False
    swModel.ClearSelection2 True

    ' --- 第 5 段：透盖密封段 (Phi48 x 60 mm, Z=244..304) ---
    boolstatus = swModel.Extension.SelectByID2("前视基准面", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    If Not boolstatus Then boolstatus = swModel.Extension.SelectByID2("Front Plane", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    Dim pln_5 As Object
    Set pln_5 = swFeatMgr.InsertRefPlane(8, 0.244000, 0, 0, 0, 0)
    pln_5.Select2 False, 0
    swSkMgr.InsertSketch True
    swSkMgr.CreateCircleByRadius 0#, 0#, 0#, 0.024000
    swSkMgr.InsertSketch True
    swFeatMgr.FeatureExtrusion2 True, False, False, 0, 0, 0.060000, 0#, False, False, False, False, 0#, 0#, False, False, False, False, True, True, True, 0, 0, False
    swModel.ClearSelection2 True

    ' --- 第 6 段：联轴器安装段 (Phi45 x 82 mm, Z=304..386) ---
    boolstatus = swModel.Extension.SelectByID2("前视基准面", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    If Not boolstatus Then boolstatus = swModel.Extension.SelectByID2("Front Plane", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    Dim pln_6 As Object
    Set pln_6 = swFeatMgr.InsertRefPlane(8, 0.304000, 0, 0, 0, 0)
    pln_6.Select2 False, 0
    swSkMgr.InsertSketch True
    swSkMgr.CreateCircleByRadius 0#, 0#, 0#, 0.022500
    swSkMgr.InsertSketch True
    swFeatMgr.FeatureExtrusion2 True, False, False, 0, 0, 0.082000, 0#, False, False, False, False, 0#, 0#, False, False, False, False, True, True, True, 0, 0, False
    swModel.ClearSelection2 True

    ' --- 键槽 1：低速轴-低速级大齿轮处 (16x10x70, t1=6.0 mm, Z_center=162.0) ---
    boolstatus = swModel.Extension.SelectByID2("上视基准面", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    If Not boolstatus Then boolstatus = swModel.Extension.SelectByID2("Top Plane", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    Dim kpln_1 As Object
    Set kpln_1 = swFeatMgr.InsertRefPlane(8, 0.027500, 0, 0, 0, 0)
    kpln_1.Select2 False, 0
    swSkMgr.InsertSketch True
    swSkMgr.CreateSketchSlot swSketchSlotCreationType_line, swSketchSlotLengthType_CenterCenter, 0.016000, 0#, -0.135000, 0#, 0#, -0.189000, 0#, 0#, 0#, 0#, 1, False
    swSkMgr.InsertSketch True
    swFeatMgr.FeatureCut4 True, False, False, 0, 0, 0.006000, 0#, False, False, False, False, 0#, 0#, False, False, False, False, False, True, True, True, True, False, 0, 0, False, False
    swModel.ClearSelection2 True

    ' --- 键槽 2：低速轴-LX3联轴器处 (14x9x70, t1=5.5 mm, Z_center=345.0) ---
    boolstatus = swModel.Extension.SelectByID2("上视基准面", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    If Not boolstatus Then boolstatus = swModel.Extension.SelectByID2("Top Plane", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    Dim kpln_2 As Object
    Set kpln_2 = swFeatMgr.InsertRefPlane(8, 0.022500, 0, 0, 0, 0)
    kpln_2.Select2 False, 0
    swSkMgr.InsertSketch True
    swSkMgr.CreateSketchSlot swSketchSlotCreationType_line, swSketchSlotLengthType_CenterCenter, 0.014000, 0#, -0.317000, 0#, 0#, -0.373000, 0#, 0#, 0#, 0#, 1, False
    swSkMgr.InsertSketch True
    swFeatMgr.FeatureCut4 True, False, False, 0, 0, 0.005500, 0#, False, False, False, False, 0#, 0#, False, False, False, False, False, True, True, True, True, False, 0, 0, False, False
    swModel.ClearSelection2 True

    ' --- 右端中心螺孔：M8 深 18 (底孔 Phi6.8 深 18.0 mm) ---
    boolstatus = swModel.Extension.SelectByID2("前视基准面", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    If Not boolstatus Then boolstatus = swModel.Extension.SelectByID2("Front Plane", "PLANE", 0, 0, 0, False, 0, Nothing, 0)
    Dim epln As Object
    Set epln = swFeatMgr.InsertRefPlane(8, 0.386000, 0, 0, 0, 0)
    epln.Select2 False, 0
    swSkMgr.InsertSketch True
    swSkMgr.CreateCircleByRadius 0#, 0#, 0#, 0.003400
    swSkMgr.InsertSketch True
    Set repairCut = swFeatMgr.FeatureCut4(True, False, False, 0, 0, 0.018000, 0#, False, False, False, False, 0#, 0#, False, False, False, False, False, True, True, True, True, False, 0, 0, False, False)
    If repairCut Is Nothing Then MsgBox "Corrected cut failed: end" : Exit Sub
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
    Print #ff, "part=3 ; bodies=" & (UBound(solidBodies)-LBound(solidBodies)+1) & " ; zmin=" & Format(box(2)*1000,"0.000") & " ; zmax=" & Format(box(5)*1000,"0.000")
    Close #ff
    swModel.ViewZoomtofit2
    Dim outDir As String: outDir = "C:\Users\Lenovo\Documents\Codex\2026-12-18\new-chat-22\outputs\"
    On Error Resume Next
    ' output directory exists
    MkDir outDir
    On Error GoTo 0
    Dim savePath As String: savePath = outDir & "03_低速轴_III轴.SLDPRT"
    swModel.Extension.SaveAs savePath, 0, 1, Nothing, longstatus, longwarnings
    swModel.ShowNamedView2 "*Isometric", 7
    swModel.ViewZoomtofit2
    swModel.SaveAs3 outDir & "03_低速轴_III轴.PNG", 0, 1
    swApp.CloseDoc swModel.GetTitle
End Sub
