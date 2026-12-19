"""Combined shaft section analysis from transverse statics and torque diagrams.

The module combines the resultant bending moment and internal torque at one
section with a supplied solid-round diameter. It reports nominal elastic
stress only; it is not a design acceptance or fatigue calculation.
"""
from dataclasses import dataclass
from math import isfinite

from mechcalc.machine_elements.shaft_strength import (
    SolidShaftNominalStress,
    calculate_solid_circular_shaft_nominal_stress,
)
from mechcalc.machine_elements.shaft_statics import ShaftStaticsResult
from mechcalc.machine_elements.shaft_torsion import ShaftTorqueDistribution


@dataclass(frozen=True)
class ShaftSectionAnalysis:
    x_m: float
    diameter_m: float
    bending_moment_y_nm: float
    bending_moment_z_nm: float
    resultant_bending_moment_nm: float
    internal_torque_nm: float
    nominal_stress: SolidShaftNominalStress


def analyze_solid_shaft_section(
    statics: ShaftStaticsResult,
    torsion: ShaftTorqueDistribution,
    x_m: float,
    diameter_m: float,
    axial_force_n: float = 0.0,
    side: str = "right",
) -> ShaftSectionAnalysis:
    """Combine bending and torsion at a section using its solid-round diameter."""
    if not isfinite(x_m):
        raise ValueError("x_m must be finite")
    if not isfinite(diameter_m) or diameter_m <= 0:
        raise ValueError("diameter_m must be finite and > 0")
    if side not in ("left", "right"):
        raise ValueError("side must be 'left' or 'right'")
    moment = statics.moment_at(x_m, side)
    internal_torque = torsion.torque_at(x_m, side)
    stress = calculate_solid_circular_shaft_nominal_stress(
        diameter_m=diameter_m,
        bending_moment_nm=moment.resultant_moment_nm,
        torque_nm=abs(internal_torque),
        axial_force_n=axial_force_n,
    )
    return ShaftSectionAnalysis(
        x_m, diameter_m, moment.moment_y_nm, moment.moment_z_nm,
        moment.resultant_moment_nm, internal_torque, stress
    )
