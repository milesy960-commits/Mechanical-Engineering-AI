"""Nominal elastic stress resultants for a solid circular shaft section.

This is a mechanics calculation only, not a design acceptance check. It omits
stress concentrations, keyways, shoulders, fatigue, residual stress, plasticity,
material allowables, reliability factors and code-specific safety factors.
"""
from dataclasses import dataclass
from math import isfinite, pi, sqrt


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
