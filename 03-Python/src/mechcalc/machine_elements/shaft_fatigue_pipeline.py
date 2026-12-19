"""End-to-end shaft fatigue evaluation using Table 15-1 and Chapter 3 factors.

The pipeline requires every correction factor and material mean-stress constant
explicitly. It reports a numerical safety check separately from engineering
release eligibility. Estimated chart inputs must be independently reviewed;
the caller must explicitly attest that all inputs have been reviewed.
"""
from dataclasses import dataclass

from .shaft_fatigue import ShaftFatigueSafetyCheck, calculate_shaft_fatigue_safety_factors
from .shaft_fatigue_factors import (
    ShaftFatigueInfluenceFactors,
    calculate_shaft_fatigue_influence_factors,
)
from .shaft_materials import ShaftFatigueLimits, select_shaft_fatigue_limits


@dataclass(frozen=True)
class ShaftFatiguePipelineResult:
    material_limits: ShaftFatigueLimits
    influence_factors: ShaftFatigueInfluenceFactors
    fatigue_check: ShaftFatigueSafetyCheck
    engineering_inputs_reviewed: bool
    engineering_release_eligible: bool
    release_note: str


def evaluate_shaft_fatigue_pipeline(
    material_grade: str,
    heat_treatment: str,
    blank_diameter_mm: float,
    bending_stress_amplitude_mpa: float,
    bending_mean_stress_mpa: float,
    torsional_stress_amplitude_mpa: float,
    torsional_mean_stress_mpa: float,
    effective_bending_notch_factor: float,
    effective_torsion_notch_factor: float,
    bending_size_factor: float,
    torsion_size_factor: float,
    bending_surface_quality_factor: float,
    torsion_surface_quality_factor: float,
    surface_strengthening_factor: float,
    bending_mean_stress_sensitivity: float,
    torsion_mean_stress_sensitivity: float,
    required_safety_factor: float,
    *,
    engineering_inputs_reviewed: bool = False,
) -> ShaftFatiguePipelineResult:
    """Run material lookup -> K_sigma/K_tau -> S_sigma/S_tau/S_ca.

    engineering_inputs_reviewed is an explicit human review attestation. It
    does not prove the inputs are correct; it only gates the release flag.
    The numeric check is still returned when review is false, but the result
    cannot be marked engineering-release eligible.
    """
    if not isinstance(engineering_inputs_reviewed, bool):
        raise ValueError("engineering_inputs_reviewed must be an explicit boolean")

    limits = select_shaft_fatigue_limits(
        material_grade, heat_treatment, blank_diameter_mm
    )
    factors = calculate_shaft_fatigue_influence_factors(
        effective_bending_notch_factor,
        effective_torsion_notch_factor,
        bending_size_factor,
        torsion_size_factor,
        bending_surface_quality_factor,
        torsion_surface_quality_factor,
        surface_strengthening_factor,
    )
    check = calculate_shaft_fatigue_safety_factors(
        limits.bending_fatigue_limit_mpa,
        limits.shear_fatigue_limit_mpa,
        bending_stress_amplitude_mpa,
        bending_mean_stress_mpa,
        torsional_stress_amplitude_mpa,
        torsional_mean_stress_mpa,
        factors.combined_bending_factor_K_sigma,
        factors.combined_torsion_factor_K_tau,
        bending_mean_stress_sensitivity,
        torsion_mean_stress_sensitivity,
        required_safety_factor,
    )
    release_eligible = check.passes and engineering_inputs_reviewed
    if release_eligible:
        note = "Numerical check passes and inputs were explicitly marked reviewed; independent design verification is still required."
    elif check.passes:
        note = "Numerical check passes, but engineering inputs have not been explicitly reviewed; not eligible for engineering release."
    else:
        note = "Numerical fatigue safety check does not meet the required safety factor."
    return ShaftFatiguePipelineResult(
        limits, factors, check, engineering_inputs_reviewed,
        release_eligible, note
    )
