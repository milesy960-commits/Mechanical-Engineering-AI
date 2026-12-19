"""Model-neutral CAD parameter bridge for calculation-derived shaft geometry.

This module exports validated, unit-explicit shaft geometry to a stable payload
that a SolidWorks adapter can consume. It does not launch CAD or infer
manufacturing details, fits, materials, chamfers, keyways, or stress approval.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from math import isfinite, pi
from typing import Any

from .shaft_geometry import SteppedShaftGeometry


@dataclass(frozen=True)
class ShaftCadSegment:
    index: int
    start_x_mm: float
    end_x_mm: float
    length_mm: float
    diameter_mm: float


@dataclass(frozen=True)
class ShaftCadParameterPayload:
    schema_version: str
    part_type: str
    units: str
    axis: str
    origin: str
    total_length_mm: float
    max_diameter_mm: float
    analytic_volume_mm3: float
    segments: tuple[ShaftCadSegment, ...]
    revolve_profile_points_mm: tuple[tuple[float, float], ...]
    geometry_status: str
    unresolved_manufacturing_details: tuple[str, ...]
    release_status: str


def build_shaft_cad_parameter_payload(
    geometry: SteppedShaftGeometry,
) -> ShaftCadParameterPayload:
    """Convert a validated stepped-shaft geometry from metres to CAD millimetres.

    The returned closed half-profile is expressed as (axial_x, radial_r)
    coordinates for a 360-degree revolve about the global X axis.
    """
    if not isinstance(geometry, SteppedShaftGeometry):
        raise TypeError("geometry must be a SteppedShaftGeometry")
    if not geometry.segments:
        raise ValueError("shaft geometry must contain at least one segment")

    segments = []
    profile = [(0.0, 0.0)]
    first = geometry.segments[0]
    profile.append((0.0, first.diameter_m * 500.0))

    previous_end_mm = 0.0
    analytic_volume_mm3 = 0.0
    max_diameter_mm = 0.0
    for index, segment in enumerate(geometry.segments, start=1):
        start_mm = segment.start_x_m * 1000.0
        end_mm = segment.end_x_m * 1000.0
        diameter_mm = segment.diameter_m * 1000.0
        if not all(isfinite(value) for value in (start_mm, end_mm, diameter_mm)):
            raise ValueError("converted CAD dimensions must be finite")
        if abs(start_mm - previous_end_mm) > 1e-6:
            raise ValueError("shaft segments must remain contiguous after mm conversion")
        if end_mm <= start_mm or diameter_mm <= 0:
            raise ValueError("CAD segment length and diameter must be positive")

        analytic_volume_mm3 += (pi / 4.0) * diameter_mm ** 2 * (end_mm - start_mm)
        max_diameter_mm = max(max_diameter_mm, diameter_mm)
        segments.append(
            ShaftCadSegment(
                index=index,
                start_x_mm=round(start_mm, 9),
                end_x_mm=round(end_mm, 9),
                length_mm=round(end_mm - start_mm, 9),
                diameter_mm=round(diameter_mm, 9),
            )
        )
        profile.append((round(end_mm, 9), round(diameter_mm / 2.0, 9)))
        if index < len(geometry.segments):
            next_radius_mm = geometry.segments[index].diameter_m * 500.0
            profile.append((round(end_mm, 9), round(next_radius_mm, 9)))
        previous_end_mm = end_mm

    total_length_mm = round(previous_end_mm, 9)
    profile.extend(((total_length_mm, 0.0), (0.0, 0.0)))

    return ShaftCadParameterPayload(
        schema_version="1.0.0",
        part_type="stepped_shaft",
        units="mm",
        axis="X",
        origin="left_end_face_center",
        total_length_mm=total_length_mm,
        max_diameter_mm=round(max_diameter_mm, 9),
        analytic_volume_mm3=round(analytic_volume_mm3, 6),
        segments=tuple(segments),
        revolve_profile_points_mm=tuple(profile),
        geometry_status="validated_contiguous_solid_round_steps",
        unresolved_manufacturing_details=(
            "material_and_heat_treatment",
            "fits_and_tolerances",
            "surface_roughness",
            "shoulder_fillet_and_chamfer_details",
            "keyways_grooves_and_retaining_features",
            "drawing_datums_and_geometric_tolerances",
        ),
        release_status="geometry_only_not_for_manufacturing_release",
    )


def shaft_cad_payload_to_dict(payload: ShaftCadParameterPayload) -> dict[str, Any]:
    """Return a JSON-serializable dictionary for a CAD adapter or manifest."""
    if not isinstance(payload, ShaftCadParameterPayload):
        raise TypeError("payload must be a ShaftCadParameterPayload")
    result = asdict(payload)
    result["segments"] = [asdict(segment) for segment in payload.segments]
    result["revolve_profile_points_mm"] = [
        [x, radius] for x, radius in payload.revolve_profile_points_mm
    ]
    return result
