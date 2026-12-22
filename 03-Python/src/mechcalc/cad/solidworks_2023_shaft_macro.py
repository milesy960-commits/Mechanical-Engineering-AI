"""Deprecated legacy VBA generator. Use 01-SolidWorks/build-stepped-shaft.ps1.

The emitted VBA has known revolve argument and axis-selection issues. The
legacy Python functions remain available for existing callers during migration.
See 01-SolidWorks/STEPPED-SHAFT-RUN.md for the supported workflow.
"""
from __future__ import annotations

from math import isclose, isfinite, pi
from pathlib import Path
from typing import Any, Mapping


def validate_shaft_payload_for_solidworks(payload: Mapping[str, Any]) -> None:
    """Reject inconsistent geometry before emitting any CAD automation code."""
    required = {
        "schema_version", "part_type", "units", "axis", "origin",
        "total_length_mm", "max_diameter_mm", "analytic_volume_mm3",
        "segments", "revolve_profile_points_mm", "geometry_status",
        "unresolved_manufacturing_details", "release_status",
    }
    missing = required.difference(payload)
    if missing:
        raise ValueError(f"shaft CAD payload missing fields: {sorted(missing)}")
    if payload["schema_version"] != "1.0.0" or payload["part_type"] != "stepped_shaft":
        raise ValueError("unsupported shaft CAD payload version or part type")
    if (payload["units"], payload["axis"], payload["origin"]) != (
        "mm", "X", "left_end_face_center"
    ):
        raise ValueError("SolidWorks adapter requires mm units and X-axis convention")
    if payload["release_status"] != "geometry_only_not_for_manufacturing_release":
        raise ValueError("payload release status is not permitted for this geometry-only adapter")

    segments = payload["segments"]
    if not isinstance(segments, list) or not segments:
        raise ValueError("segments must be a non-empty list")
    volume = 0.0
    previous_end = 0.0
    maximum_diameter = 0.0
    for index, segment in enumerate(segments, start=1):
        if segment.get("index") != index:
            raise ValueError("segment indices must be sequential from 1")
        values = (
            segment.get("start_x_mm"), segment.get("end_x_mm"),
            segment.get("length_mm"), segment.get("diameter_mm"),
        )
        if any(not isinstance(v, (int, float)) or not isfinite(v) for v in values):
            raise ValueError(f"segment {index} dimensions must be finite numbers")
        start, end, length, diameter = map(float, values)
        if not isclose(start, previous_end, abs_tol=1e-7):
            raise ValueError("segments must be contiguous and start at x=0")
        if end <= start or diameter <= 0 or not isclose(end - start, length, abs_tol=1e-7):
            raise ValueError(f"segment {index} has inconsistent or non-positive geometry")
        volume += pi * diameter**2 * length / 4.0
        maximum_diameter = max(maximum_diameter, diameter)
        previous_end = end

    if not isclose(float(payload["total_length_mm"]), previous_end, abs_tol=1e-7):
        raise ValueError("total_length_mm does not match final segment end")
    if not isclose(float(payload["max_diameter_mm"]), maximum_diameter, abs_tol=1e-7):
        raise ValueError("max_diameter_mm does not match segment diameters")
    if not isclose(float(payload["analytic_volume_mm3"]), volume, rel_tol=1e-8, abs_tol=1e-4):
        raise ValueError("analytic_volume_mm3 does not match independent segment integration")

    points = payload["revolve_profile_points_mm"]
    if not isinstance(points, list) or len(points) < 4:
        raise ValueError("revolve profile must contain at least four points")
    if points[0] != points[-1] or points[0] != [0, 0]:
        raise ValueError("revolve profile must be closed at the origin")
    for point in points:
        if (
            not isinstance(point, list) or len(point) != 2
            or any(not isinstance(v, (int, float)) or not isfinite(v) for v in point)
            or point[0] < 0 or point[1] < 0
        ):
            raise ValueError("profile points must be finite non-negative [x_mm, radius_mm] pairs")

    # Rebuild the exact expected half-profile from the validated segments.
    # This prevents a valid segment list from being paired with a different
    # sketch contour that would silently create the wrong SolidWorks solid.
    expected_profile = [[0.0, 0.0], [0.0, float(segments[0]["diameter_mm"]) / 2.0]]
    for index, segment in enumerate(segments):
        end_x = float(segment["end_x_mm"])
        radius = float(segment["diameter_mm"]) / 2.0
        expected_profile.append([end_x, radius])
        if index + 1 < len(segments):
            next_radius = float(segments[index + 1]["diameter_mm"]) / 2.0
            expected_profile.append([end_x, next_radius])
    expected_profile.extend([[previous_end, 0.0], [0.0, 0.0]])

    if len(points) != len(expected_profile):
        raise ValueError("revolve profile point count does not match segment geometry")
    for index, (actual, expected) in enumerate(zip(points, expected_profile), start=1):
        if not (
            isclose(float(actual[0]), expected[0], abs_tol=1e-7)
            and isclose(float(actual[1]), expected[1], abs_tol=1e-7)
        ):
            raise ValueError(
                f"revolve profile point {index} does not match segment geometry"
            )


def _vba_number(value: float) -> str:
    """Use invariant decimal literals and avoid locale-dependent commas."""
    return format(float(value), ".12g")


def generate_solidworks_2023_shaft_macro(
    payload: Mapping[str, Any],
    output_sldprt_path: str,
) -> str:
    """Generate an experimental VBA macro for a 360-degree shaft revolve.

    The macro requires an already-open blank SolidWorks part document. It
    creates a sketch on the first reference plane, draws the closed half
    profile in metres, revolves about its horizontal centerline, rebuilds,
    and saves to the explicitly supplied path.
    """
    validate_shaft_payload_for_solidworks(payload)
    if not output_sldprt_path or not output_sldprt_path.lower().endswith(".sldprt"):
        raise ValueError("output_sldprt_path must be an explicit .SLDPRT path")

    points = payload["revolve_profile_points_mm"]
    point_lines = []
    for index, (x_mm, radius_mm) in enumerate(points, start=1):
        point_lines.append(
            f"    x({index}) = {_vba_number(x_mm / 1000.0)}"
        )
        point_lines.append(
            f"    y({index}) = {_vba_number(radius_mm / 1000.0)}"
        )
    point_assignments = "\n".join(point_lines)
    path_literal = output_sldprt_path.replace('"', '""')
    count = len(points)

    return f'''Option Explicit

' EXPERIMENTAL adapter: SolidWorks 2023 runtime validation is still required.
' Input contract: shaft-cad-parameters-1.0.0.json, millimetres, revolve about X.
' This creates geometry only; it does not add chamfers, fillets, keyways,
' material, tolerances, roughness, or manufacturing release metadata.

Dim swApp As SldWorks.SldWorks
Dim swModel As SldWorks.ModelDoc2
Dim swSketchMgr As SldWorks.SketchManager
Dim swFeatMgr As SldWorks.FeatureManager
Dim swPlane As SldWorks.Feature
Dim swFeat As SldWorks.Feature
Dim swAxis As SldWorks.SketchSegment
Dim swSeg As SldWorks.SketchSegment
Dim swSketch As SldWorks.Feature
Dim vFeat As SldWorks.Feature
Dim vBodies As Variant
Dim i As Long
Dim x(1 To {count}) As Double
Dim y(1 To {count}) As Double
Dim outputPath As String

Sub main()
    On Error GoTo Fail

    Set swApp = Application.SldWorks
    Set swModel = swApp.ActiveDoc
    If swModel Is Nothing Then
        Err.Raise vbObjectError + 100, "MechAI", _
            "Open a blank SolidWorks part document before running this macro."
    End If
    If swModel.GetType <> swDocPART Then
        Err.Raise vbObjectError + 101, "MechAI", _
            "Active document must be a part, not an assembly or drawing."
    End If

    vBodies = swModel.GetBodies2(swSolidBody, False)
    If Not IsEmpty(vBodies) Then
        If Not IsArray(vBodies) Then
            Err.Raise vbObjectError + 113, "MechAI", _
                "SolidWorks returned an invalid pre-existing body collection."
        End If
        If UBound(vBodies) >= LBound(vBodies) Then
            Err.Raise vbObjectError + 114, "MechAI", _
                "Active part must be blank; existing solid bodies were found."
        End If
    End If

    outputPath = "{path_literal}"
{point_assignments}

    Set swFeat = swModel.FirstFeature
    Do While Not swFeat Is Nothing
        If swFeat.GetTypeName2 = "RefPlane" Then
            Set swPlane = swFeat
            Exit Do
        End If
        Set swFeat = swFeat.GetNextFeature
    Loop
    If swPlane Is Nothing Then
        Err.Raise vbObjectError + 102, "MechAI", _
            "No reference plane found in the active part."
    End If

    swModel.ClearSelection2 True
    If Not swPlane.Select2(False, 0) Then
        Err.Raise vbObjectError + 103, "MechAI", "Failed to select sketch plane."
    End If
    Set swSketchMgr = swModel.SketchManager
    Set swFeatMgr = swModel.FeatureManager
    swSketchMgr.InsertSketch True

    Set swAxis = swSketchMgr.CreateCenterLine(-0.01, 0#, 0#, _
        (CDbl({ _vba_number(float(payload["total_length_mm"]) / 1000.0)})) + 0.01, 0#, 0#)
    If swAxis Is Nothing Then
        Err.Raise vbObjectError + 104, "MechAI", "Failed to create revolve axis."
    End If

    For i = 1 To {count} - 1
        Set swSeg = swSketchMgr.CreateLine(x(i), y(i), 0#, _
            x(i + 1), y(i + 1), 0#)
        If swSeg Is Nothing Then
            Err.Raise vbObjectError + 105, "MechAI", _
                "Failed to create profile segment " & CStr(i)
        End If
    Next i

    swSketchMgr.InsertSketch True
    ' Locate the newly created sketch profile in the feature tree.
    Set swFeat = swModel.FirstFeature
    Do While Not swFeat Is Nothing
        If swFeat.GetTypeName2 = "ProfileFeature" Then
            Set swSketch = swFeat
        End If
        Set swFeat = swFeat.GetNextFeature
    Loop
    If swSketch Is Nothing Then
        Err.Raise vbObjectError + 111, "MechAI", _
            "Could not locate the shaft profile sketch in the feature tree."
    End If

    swModel.ClearSelection2 True
    If Not swAxis.Select4(False, Nothing) Then
        Err.Raise vbObjectError + 106, "MechAI", _
            "Failed to select the sketch centerline as revolve axis."
    End If
    If Not swSketch.Select2(True, 0) Then
        Err.Raise vbObjectError + 107, "MechAI", _
            "Failed to select the closed shaft profile."
    End If

    Set vFeat = swFeatMgr.FeatureRevolve2(True, True, False, False, _
        False, False, 6.283185307179586, 0#, 0, 0, False, False, _
        0#, 0#, 0, 0#, 0#, True, True, True)
    If vFeat Is Nothing Then
        Err.Raise vbObjectError + 108, "MechAI", _
            "SolidWorks revolve feature creation failed."
    End If

    swModel.ClearSelection2 True
    swModel.EditRebuild3
    vBodies = swModel.GetBodies2(swSolidBody, False)
    If IsEmpty(vBodies) Then
        Err.Raise vbObjectError + 109, "MechAI", "No solid body was created."
    ElseIf Not IsArray(vBodies) Then
        Err.Raise vbObjectError + 112, "MechAI", "SolidWorks returned an invalid body collection."
    ElseIf UBound(vBodies) < LBound(vBodies) Then
        Err.Raise vbObjectError + 109, "MechAI", "No solid body was created."
    ElseIf (UBound(vBodies) - LBound(vBodies) + 1) <> 1 Then
        Err.Raise vbObjectError + 115, "MechAI", _
            "Expected exactly one solid body; multiple bodies were created."
    End If
    If Not swModel.SaveAs3(outputPath, 0, 1) Then
        Err.Raise vbObjectError + 110, "MechAI", _
            "SolidWorks could not save the SLDPRT to: " & outputPath
    End If

    MsgBox "Stepped shaft created and saved. Reopen and independently verify " & _
        "length, max diameter, volume and solid-body count before acceptance.", _
        vbInformation, "Mechanical Engineering AI"
    Exit Sub

Fail:
    MsgBox "SolidWorks shaft adapter failed (" & CStr(Err.Number) & "): " & _
        Err.Description, vbCritical, "Mechanical Engineering AI"
End Sub
'''


def write_solidworks_2023_shaft_macro(
    payload: Mapping[str, Any],
    output_sldprt_path: str,
    macro_path: str | Path,
) -> Path:
    """Write generated VBA source as UTF-8 text and return its exact path."""
    target = Path(macro_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        generate_solidworks_2023_shaft_macro(payload, output_sldprt_path),
        encoding="utf-8",
        newline="\n",
    )
    return target
