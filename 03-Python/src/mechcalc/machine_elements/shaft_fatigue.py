"""Fatigue safety-factor equations for shaft bending and torsion.

Implements textbook shaft relations (15-6) to (15-8).

IMPORTANT: bending_effective_stress_concentration and
torsion_effective_stress_concentration arguments are the uppercase combined
fatigue influence factors K_sigma and K_tau from Chapter 3 Eqs. (3-12)/(3-16),
NOT lowercase local effective notch factors k_sigma/k_tau from Eqs. (3-3)/(3-4),
and NOT theoretical alpha values. Use shaft_fatigue_factors.py to construct
K_sigma/K_tau from k, epsilon, beta and beta_q before calling.

All material limits, stress amplitudes/means and mean-stress material
coefficients are supplied explicitly; no missing factor is silently inferred.
"""
from dataclasses import dataclass
from math import isfinite, sqrt

from .shaft_materials import ShaftFatigueLimits, select_shaft_fatigue_limits


@dataclass(frozen=True)
class ShaftFatigueSafetyCheck:
    bending_safety_factor: float
    torsion_safety_factor: float
    combined_safety_factor: float
    required_safety_factor: float
    passes: bool


def calculate_shaft_fatigue_safety_factors(
    bending_fatigue_limit_mpa: float,
    shear_fatigue_limit_mpa: float,
    bending_stress_amplitude_mpa: float,
    bending_mean_stress_mpa: float,
    torsional_stress_amplitude_mpa: float,
    torsional_mean_stress_mpa: float,
    bending_effective_stress_concentration: float,
    torsion_effective_stress_concentration: float,
    bending_mean_stress_sensitivity: float,
    torsion_mean_stress_sensitivity: float,
    required_safety_factor: float,
) -> ShaftFatigueSafetyCheck:
    """Calculate S_sigma, S_tau and combined S_ca per Eqs. (15-6)–(15-8).

    The two effective_stress_concentration inputs must be uppercase combined
    K_sigma/K_tau factors from Eqs. (3-12)/(3-16), not lowercase k.

    S_sigma = sigma_-1 / (K_sigma*sigma_a + phi_sigma*sigma_m)
    S_tau   = tau_-1 / (K_tau*tau_a + phi_tau*tau_m)
    S_ca    = 1 / sqrt(1/S_sigma**2 + 1/S_tau**2)
    """
    values = {
        "bending_fatigue_limit_mpa": bending_fatigue_limit_mpa,
        "shear_fatigue_limit_mpa": shear_fatigue_limit_mpa,
        "bending_stress_amplitude_mpa": bending_stress_amplitude_mpa,
        "bending_mean_stress_mpa": bending_mean_stress_mpa,
        "torsional_stress_amplitude_mpa": torsional_stress_amplitude_mpa,
        "torsional_mean_stress_mpa": torsional_mean_stress_mpa,
        "bending_effective_stress_concentration": bending_effective_stress_concentration,
        "torsion_effective_stress_concentration": torsion_effective_stress_concentration,
        "bending_mean_stress_sensitivity": bending_mean_stress_sensitivity,
        "torsion_mean_stress_sensitivity": torsion_mean_stress_sensitivity,
        "required_safety_factor": required_safety_factor,
    }
    for name, value in values.items():
        if not isfinite(value):
            raise ValueError(f"{name} must be finite")
    if bending_fatigue_limit_mpa <= 0 or shear_fatigue_limit_mpa <= 0:
        raise ValueError("fatigue limits must be > 0")
    if bending_stress_amplitude_mpa < 0 or torsional_stress_amplitude_mpa < 0:
        raise ValueError("stress amplitudes must be >= 0")
    if bending_effective_stress_concentration <= 0 or torsion_effective_stress_concentration <= 0:
        raise ValueError("effective stress concentration factors must be > 0")
    if bending_mean_stress_sensitivity < 0 or torsion_mean_stress_sensitivity < 0:
        raise ValueError("mean-stress sensitivity factors must be >= 0")
    if required_safety_factor <= 0:
        raise ValueError("required_safety_factor must be > 0")

    bending_denominator = (
        bending_effective_stress_concentration * bending_stress_amplitude_mpa
        + bending_mean_stress_sensitivity * bending_mean_stress_mpa
    )
    torsion_denominator = (
        torsion_effective_stress_concentration * torsional_stress_amplitude_mpa
        + torsion_mean_stress_sensitivity * torsional_mean_stress_mpa
    )
    if bending_denominator <= 0 or torsion_denominator <= 0:
        raise ValueError("fatigue denominator must be > 0 for both stress modes")

    s_bending = bending_fatigue_limit_mpa / bending_denominator
    s_torsion = shear_fatigue_limit_mpa / torsion_denominator
    combined = 1.0 / sqrt(1.0 / s_bending**2 + 1.0 / s_torsion**2)
    return ShaftFatigueSafetyCheck(
        s_bending, s_torsion, combined, required_safety_factor,
        combined >= required_safety_factor
    )


@dataclass(frozen=True)
class TableBackedShaftFatigueCheck:
    material_limits: ShaftFatigueLimits
    fatigue_check: ShaftFatigueSafetyCheck


def evaluate_shaft_fatigue_from_table15_1(
    material_grade: str,
    heat_treatment: str,
    blank_diameter_mm: float,
    bending_stress_amplitude_mpa: float,
    bending_mean_stress_mpa: float,
    torsional_stress_amplitude_mpa: float,
    torsional_mean_stress_mpa: float,
    bending_effective_stress_concentration: float,
    torsion_effective_stress_concentration: float,
    bending_mean_stress_sensitivity: float,
    torsion_mean_stress_sensitivity: float,
    required_safety_factor: float,
) -> TableBackedShaftFatigueCheck:
    """Use Table 15-1 fatigue limits, while requiring all correction factors explicitly."""
    limits = select_shaft_fatigue_limits(
        material_grade, heat_treatment, blank_diameter_mm
    )
    check = calculate_shaft_fatigue_safety_factors(
        limits.bending_fatigue_limit_mpa,
        limits.shear_fatigue_limit_mpa,
        bending_stress_amplitude_mpa,
        bending_mean_stress_mpa,
        torsional_stress_amplitude_mpa,
        torsional_mean_stress_mpa,
        bending_effective_stress_concentration,
        torsion_effective_stress_concentration,
        bending_mean_stress_sensitivity,
        torsion_mean_stress_sensitivity,
        required_safety_factor,
    )
    return TableBackedShaftFatigueCheck(limits, check)
