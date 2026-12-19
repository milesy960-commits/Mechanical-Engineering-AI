"""Preliminary mesh-force calculations for external spur gears.

Equations for a standard spur gear pair:
Ft = 2*T/d
Fr = Ft*tan(alpha)
Fn = Ft/cos(alpha)
Fa = 0

T is the torque on the gear being evaluated [N·m], d its reference/pitch
diameter [m], and alpha the reference pressure angle [degrees].
These relations do not cover helical, bevel, worm or internal-gear-specific
geometry conventions. Confirm load direction and sign convention separately.
"""
from dataclasses import dataclass
from math import cos, isfinite, radians, sin, tan


@dataclass(frozen=True)
class SpurGearMeshForces:
    tangential_force_n: float
    radial_force_n: float
    normal_force_n: float
    axial_force_n: float
    pressure_angle_deg: float


def calculate_spur_gear_mesh_forces(
    torque_nm: float,
    reference_diameter_m: float,
    pressure_angle_deg: float = 20.0,
) -> SpurGearMeshForces:
    """Return force magnitudes for a standard spur-gear mesh."""
    for name, value in (
        ("torque_nm", torque_nm),
        ("reference_diameter_m", reference_diameter_m),
    ):
        if not isfinite(value) or value <= 0:
            raise ValueError(f"{name} must be finite and > 0")
    if not isfinite(pressure_angle_deg) or not (0.0 < pressure_angle_deg < 90.0):
        raise ValueError("pressure_angle_deg must be finite and between 0 and 90")
    alpha = radians(pressure_angle_deg)
    ft = 2.0 * torque_nm / reference_diameter_m
    fr = ft * tan(alpha)
    fn = ft / cos(alpha)
    return SpurGearMeshForces(ft, fr, fn, 0.0, pressure_angle_deg)
