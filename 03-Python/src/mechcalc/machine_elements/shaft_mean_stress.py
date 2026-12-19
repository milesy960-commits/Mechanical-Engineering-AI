"""Material mean-stress sensitivity constants from Chapter 3 Eqs. (3-6)/(3-15).

phi_sigma = (2*sigma_-1 - sigma_0) / sigma_0
phi_tau   = (2*tau_-1 - tau_0) / tau_0

sigma_0 is the pulsating-cycle bending fatigue limit; tau_0 is the pulsating-cycle
torsional fatigue limit, as defined by the textbook limit-stress diagram.
The book also notes phi_tau may be approximated as 0.5*phi_sigma. The
approximation is a separate explicit choice, not an automatic fallback.
"""
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class ShaftMeanStressSensitivity:
    bending_phi_sigma: float
    torsion_phi_tau: float
    torsion_source: str
    source_id: str
    bending_equation_id: str
    torsion_equation_id: str
    printed_page: int
    pdf_page: int


def calculate_bending_mean_stress_sensitivity_phi(
    bending_fatigue_limit_mpa: float,
    sigma_0_mpa: float,
) -> float:
    """Calculate phi_sigma per Eq. (3-6); sigma_0 is the pulsating-cycle bending fatigue limit."""
    if not isfinite(bending_fatigue_limit_mpa) or not isfinite(sigma_0_mpa):
        raise ValueError("bending fatigue limit and sigma_0 must be finite")
    if bending_fatigue_limit_mpa <= 0 or sigma_0_mpa <= 0:
        raise ValueError("bending fatigue limit and sigma_0 must be > 0")
    phi = (2.0 * bending_fatigue_limit_mpa - sigma_0_mpa) / sigma_0_mpa
    if phi < 0:
        raise ValueError("Eq. (3-6) produced negative phi_sigma; verify sigma_0 and material data")
    return phi


def calculate_torsional_mean_stress_sensitivity_phi(
    torsional_fatigue_limit_mpa: float,
    tau_0_mpa: float,
) -> float:
    """Calculate phi_tau per Eq. (3-15); tau_0 is the pulsating-cycle torsional fatigue limit."""
    if not isfinite(torsional_fatigue_limit_mpa) or not isfinite(tau_0_mpa):
        raise ValueError("torsional fatigue limit and tau_0 must be finite")
    if torsional_fatigue_limit_mpa <= 0 or tau_0_mpa <= 0:
        raise ValueError("torsional fatigue limit and tau_0 must be > 0")
    phi = (2.0 * torsional_fatigue_limit_mpa - tau_0_mpa) / tau_0_mpa
    if phi < 0:
        raise ValueError("Eq. (3-15) produced negative phi_tau; verify tau_0 and material data")
    return phi


def approximate_torsional_phi_from_bending(
    phi_sigma: float,
    *,
    use_textbook_approximation: bool = False,
) -> float:
    """Return phi_tau≈0.5*phi_sigma only after explicit approximation opt-in."""
    if not use_textbook_approximation:
        raise ValueError("pass use_textbook_approximation=True to apply phi_tau≈0.5*phi_sigma")
    if not isfinite(phi_sigma) or phi_sigma < 0:
        raise ValueError("phi_sigma must be finite and >= 0")
    return 0.5 * phi_sigma


def build_shaft_mean_stress_sensitivity(
    bending_fatigue_limit_mpa: float,
    sigma_0_mpa: float,
    *,
    torsional_fatigue_limit_mpa: float | None = None,
    tau_0_mpa: float | None = None,
    use_textbook_torsion_approximation: bool = False,
) -> ShaftMeanStressSensitivity:
    """Build phi_sigma/phi_tau, either from torsion material data or explicit approximation."""
    phi_sigma = calculate_bending_mean_stress_sensitivity_phi(
        bending_fatigue_limit_mpa, sigma_0_mpa
    )
    if torsional_fatigue_limit_mpa is not None or tau_0_mpa is not None:
        if torsional_fatigue_limit_mpa is None or tau_0_mpa is None:
            raise ValueError("provide both torsional_fatigue_limit_mpa and tau_0_mpa")
        if use_textbook_torsion_approximation:
            raise ValueError("choose direct torsion data OR the textbook approximation, not both")
        phi_tau = calculate_torsional_mean_stress_sensitivity_phi(
            torsional_fatigue_limit_mpa, tau_0_mpa
        )
        source = "direct_eq_3_15"
    else:
        phi_tau = approximate_torsional_phi_from_bending(
            phi_sigma, use_textbook_approximation=use_textbook_torsion_approximation
        )
        source = "textbook_approximation_0.5_phi_sigma"
    return ShaftMeanStressSensitivity(
        phi_sigma, phi_tau, source, "BK-MD11-1to4",
        "式(3-6)", "式(3-15)", 27, 31
    )
