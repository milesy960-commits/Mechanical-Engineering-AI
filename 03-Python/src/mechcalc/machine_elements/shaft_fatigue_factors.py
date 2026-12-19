"""Combined fatigue influence factors from textbook Eqs. (3-12) and (3-16).

K_sigma = (k_sigma/epsilon_sigma + 1/beta_sigma - 1) / beta_q
K_tau   = (k_tau/epsilon_tau + 1/beta_tau - 1) / beta_q

Here k_sigma/k_tau are effective stress concentration factors, not theoretical
alpha values. beta_q is the surface-strengthening factor. All inputs are
required explicitly; untreated condition must be represented by beta_q=1.0
as an explicit engineering choice, not an implicit default.
"""
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class ShaftFatigueInfluenceFactors:
    effective_bending_notch_factor: float
    effective_torsion_notch_factor: float
    bending_size_factor: float
    torsion_size_factor: float
    bending_surface_quality_factor: float
    torsion_surface_quality_factor: float
    surface_strengthening_factor: float
    combined_bending_factor_K_sigma: float
    combined_torsion_factor_K_tau: float
    source_id: str
    bending_equation_id: str
    torsion_equation_id: str
    printed_page: int
    pdf_page: int


def calculate_effective_stress_concentration_from_theoretical(
    theoretical_alpha: float,
    notch_sensitivity_q: float,
) -> float:
    """Calculate k = 1 + q(alpha - 1), textbook Eqs. (3-3)/(3-4)."""
    if not isfinite(theoretical_alpha) or theoretical_alpha < 1:
        raise ValueError("theoretical_alpha must be finite and >= 1")
    if not isfinite(notch_sensitivity_q) or not 0 <= notch_sensitivity_q <= 1:
        raise ValueError("notch_sensitivity_q must be finite and within [0, 1]")
    return 1.0 + notch_sensitivity_q * (theoretical_alpha - 1.0)


def calculate_shaft_fatigue_influence_factors(
    effective_bending_notch_factor: float,
    effective_torsion_notch_factor: float,
    bending_size_factor: float,
    torsion_size_factor: float,
    bending_surface_quality_factor: float,
    torsion_surface_quality_factor: float,
    surface_strengthening_factor: float,
) -> ShaftFatigueInfluenceFactors:
    """Calculate combined K_sigma and K_tau using textbook Eqs. (3-12)/(3-16).

    K_sigma = (k_sigma/epsilon_sigma + 1/beta_sigma - 1)/beta_q
    K_tau   = (k_tau/epsilon_tau + 1/beta_tau - 1)/beta_q

    No factor is inferred or defaulted. In particular, callers must explicitly
    supply beta_q=1.0 when no strengthening treatment is present, and must
    explicitly supply beta_tau (which may be beta_sigma only when the textbook
    approximation is intentionally selected and recorded).
    """
    values = {
        "effective_bending_notch_factor": effective_bending_notch_factor,
        "effective_torsion_notch_factor": effective_torsion_notch_factor,
        "bending_size_factor": bending_size_factor,
        "torsion_size_factor": torsion_size_factor,
        "bending_surface_quality_factor": bending_surface_quality_factor,
        "torsion_surface_quality_factor": torsion_surface_quality_factor,
        "surface_strengthening_factor": surface_strengthening_factor,
    }
    for name, value in values.items():
        if not isfinite(value) or value <= 0:
            raise ValueError(f"{name} must be finite and > 0")
    if effective_bending_notch_factor < 1 or effective_torsion_notch_factor < 1:
        raise ValueError("effective notch factors k_sigma and k_tau must be >= 1")
    if bending_size_factor > 1.2 or torsion_size_factor > 1.0:
        raise ValueError("size factors exceed the chart's documented upper range")
    if bending_surface_quality_factor > 1.0 or torsion_surface_quality_factor > 1.0:
        raise ValueError("surface-quality factors beta must be <= 1")
    if surface_strengthening_factor < 1.0:
        raise ValueError("surface-strengthening factor beta_q must be >= 1")

    k_sigma = (
        effective_bending_notch_factor / bending_size_factor
        + 1.0 / bending_surface_quality_factor - 1.0
    ) / surface_strengthening_factor
    k_tau = (
        effective_torsion_notch_factor / torsion_size_factor
        + 1.0 / torsion_surface_quality_factor - 1.0
    ) / surface_strengthening_factor
    if k_sigma <= 0 or k_tau <= 0:
        raise ValueError("combined fatigue influence factors must be > 0")
    return ShaftFatigueInfluenceFactors(
        effective_bending_notch_factor, effective_torsion_notch_factor,
        bending_size_factor, torsion_size_factor,
        bending_surface_quality_factor, torsion_surface_quality_factor,
        surface_strengthening_factor, k_sigma, k_tau,
        "BK-MD11-1to4", "式(3-12)", "式(3-16)", 28, 32
    )
