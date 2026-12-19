"""Combined shaft section analysis from transverse statics and torque diagrams.

The module combines the resultant bending moment and internal torque at one
section with a supplied solid-round diameter. It reports nominal elastic
stress and, when explicitly requested, the textbook Eq. (15-5) equivalent
stress using the declared torque load case.
"""
from dataclasses import dataclass
from math import isfinite

from mechcalc.machine_elements.shaft_strength import (
    SolidShaftNominalStress,
    TextbookShaftEquivalentStress,
    TorqueLoadCase,
    calculate_solid_circular_shaft_nominal_stress,
    calculate_textbook_shaft_equivalent_stress,
)
from mechcalc.machine_elements.shaft_geometry import SteppedShaftGeometry\nfrom mechcalc.machine_elements.shaft_statics import ShaftStaticsResult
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
    textbook_equivalent_stress: TextbookShaftEquivalentStress | None


def analyze_solid_shaft_section(
    statics: ShaftStaticsResult,
    torsion: ShaftTorqueDistribution,
    x_m: float,
    diameter_m: float,
    axial_force_n: float = 0.0,
    side: str = "right",
    torque_load_case: TorqueLoadCase | None = None,
) -> ShaftSectionAnalysis:
    """Combine section bending/torsion; textbook check requires explicit load case."""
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
    textbook_stress = None
    if torque_load_case is not None:
        textbook_stress = calculate_textbook_shaft_equivalent_stress(
            diameter_m, moment.resultant_moment_nm, abs(internal_torque),
            torque_load_case
        )
    return ShaftSectionAnalysis(
        x_m, diameter_m, moment.moment_y_nm, moment.moment_z_nm,
        moment.resultant_moment_nm, internal_torque, stress, textbook_stress
    )



def analyze_stepped_shaft_section(
    statics: ShaftStaticsResult,
    torsion: ShaftTorqueDistribution,
    geometry: SteppedShaftGeometry,
    x_m: float,
    axial_force_n: float = 0.0,
    side: str = "right",
    torque_load_case: TorqueLoadCase | None = None,
) -> ShaftSectionAnalysis:
    """Analyze a stepped-shaft section using the local diameter on the chosen side.

    This selects the local nominal diameter only. It does not calculate
    shoulder/keyway stress concentration or fatigue factors.
    """
    if abs(geometry.length_m - torsion.length_m) > 1e-9:
        raise ValueError("shaft geometry length must match torque model length")
    diameter_m = geometry.diameter_at(x_m, side)
    return analyze_solid_shaft_section(
        statics, torsion, x_m, diameter_m, axial_force_n, side,
        torque_load_case
    )
