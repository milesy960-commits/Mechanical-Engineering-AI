"""Nominal elastic stress resultants for a solid circular shaft section.

This is a mechanics calculation only, not a design acceptance check. It omits
stress concentrations, keyways, shoulders, fatigue, residual stress, plasticity,
material allowables, reliability factors and code-specific safety factors.
"""
from dataclasses import dataclass
from enum import Enum
from math import isfinite, pi, sqrt

from mechcalc.machine_elements.shaft_materials import (
    ShaftAllowableStress,
    select_shaft_allowable_bending_stress,
)


@dataclass(frozen=True)
class SolidShaftNominalStress:
    axial_stress_pa: float
    bending_stress_pa: float
    torsional_shear_stress_pa: float
    maximum_absolute_normal_stress_pa: float
    von_mises_stress_pa: float
    maximum_shear_stress_pa: float


def calculate_solid_circular_shaft_nominal_stress(
    diameter_m: float,
    bending_moment_nm: float,
    torque_nm: float,
    axial_force_n: float = 0.0,
) -> SolidShaftNominalStress:
    """Calculate nominal elastic stresses at the outer fiber of a solid round shaft.

    Bending moment and torque are magnitudes (>= 0). Axial force is signed;
    returned axial stress preserves its sign. The maximum absolute normal
    stress conservatively combines absolute axial and bending magnitudes.
    """
    for name, value in (
        ("diameter_m", diameter_m),
        ("bending_moment_nm", bending_moment_nm),
        ("torque_nm", torque_nm),
        ("axial_force_n", axial_force_n),
    ):
        if not isfinite(value):
            raise ValueError(f"{name} must be finite")
    if diameter_m <= 0:
        raise ValueError("diameter_m must be > 0")
    if bending_moment_nm < 0 or torque_nm < 0:
        raise ValueError("bending_moment_nm and torque_nm are magnitudes >= 0")

    area = pi * diameter_m**2 / 4.0
    section_modulus = pi * diameter_m**3 / 32.0
    polar_section_modulus = pi * diameter_m**3 / 16.0
    sigma_axial = axial_force_n / area
    sigma_bending = bending_moment_nm / section_modulus
    tau_torsion = torque_nm / polar_section_modulus
    sigma_normal_max = abs(sigma_axial) + sigma_bending
    von_mises = sqrt(sigma_normal_max**2 + 3.0 * tau_torsion**2)
    max_shear = sqrt((sigma_normal_max / 2.0) ** 2 + tau_torsion**2)
    return SolidShaftNominalStress(
        sigma_axial, sigma_bending, tau_torsion,
        sigma_normal_max, von_mises, max_shear
    )



class TorqueLoadCase(str, Enum):
    STEADY = "steady"
    PULSATING = "pulsating"
    ALTERNATING = "alternating"


@dataclass(frozen=True)
class TextbookShaftEquivalentStress:
    alpha: float
    section_modulus_m3: float
    equivalent_stress_pa: float
    torque_load_case: TorqueLoadCase


def calculate_textbook_shaft_equivalent_stress(
    diameter_m: float,
    bending_moment_nm: float,
    torque_nm: float,
    torque_load_case: TorqueLoadCase,
) -> TextbookShaftEquivalentStress:
    """Calculate solid-round shaft equivalent stress per MD11 Eq. (15-5).

    For a solid circular shaft, W = pi*d**3/32 and
    sigma_ca = sqrt(M**2 + (alpha*T)**2) / W.
    The textbook sets alpha=0.3 for steady torque, 0.6 for pulsating torque,
    and 1.0 for symmetric alternating torque. This function does not compare
    the result with the material allowable stress [sigma_-1].
    """
    for name, value in (
        ("diameter_m", diameter_m),
        ("bending_moment_nm", bending_moment_nm),
        ("torque_nm", torque_nm),
    ):
        if not isfinite(value):
            raise ValueError(f"{name} must be finite")
    if diameter_m <= 0:
        raise ValueError("diameter_m must be > 0")
    if bending_moment_nm < 0 or torque_nm < 0:
        raise ValueError("bending_moment_nm and torque_nm must be magnitudes >= 0")
    try:
        load_case = TorqueLoadCase(torque_load_case)
    except ValueError as exc:
        raise ValueError("unsupported torque_load_case") from exc
    alpha = {
        TorqueLoadCase.STEADY: 0.3,
        TorqueLoadCase.PULSATING: 0.6,
        TorqueLoadCase.ALTERNATING: 1.0,
    }[load_case]
    section_modulus = pi * diameter_m**3 / 32.0
    equivalent = sqrt(
        bending_moment_nm**2 + (alpha * torque_nm)**2
    ) / section_modulus
    return TextbookShaftEquivalentStress(
        alpha, section_modulus, equivalent, load_case
    )



@dataclass(frozen=True)
class TextbookShaftStrengthCheck:
    equivalent_stress: TextbookShaftEquivalentStress
    allowable_stress: ShaftAllowableStress
    utilization_ratio: float
    stress_margin_mpa: float
    passes: bool


def evaluate_textbook_shaft_bending_strength(
    diameter_m: float,
    bending_moment_nm: float,
    torque_nm: float,
    torque_load_case: TorqueLoadCase,
    material_grade: str,
    heat_treatment: str,
    *,
    blank_diameter_mm: float,
) -> TextbookShaftStrengthCheck:
    """Evaluate solid-round shaft bending/torsion against MD11 Table 15-1.

    Uses Eq. (15-5) and the exact Table 15-1 material/treatment/blank-diameter row.
    It performs no interpolation, no safety-factor addition, and no notch,
    keyway, fatigue-spectrum or stress-concentration correction.
    """
    equivalent = calculate_textbook_shaft_equivalent_stress(
        diameter_m, bending_moment_nm, torque_nm, torque_load_case
    )
    allowable = select_shaft_allowable_bending_stress(
        material_grade, heat_treatment, blank_diameter_mm
    )
    utilization = equivalent.equivalent_stress_pa / (
        allowable.allowable_bending_stress_mpa * 1e6
    )
    margin = allowable.allowable_bending_stress_mpa - (
        equivalent.equivalent_stress_pa / 1e6
    )
    return TextbookShaftStrengthCheck(
        equivalent, allowable, utilization, margin, utilization <= 1.0
    )
