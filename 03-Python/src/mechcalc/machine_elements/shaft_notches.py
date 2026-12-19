"""Source-backed effective notch stress concentration factors, Chapter 3.

Exact values transcribed from Appendix Tables 3-4 and 3-5 of
《机械设计》第十一版, printed page 45 (PDF physical page 49).
No interpolation is performed; missing table cells are not guessed.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class ShaftNotchCoefficient:
    notch_type: str
    stress_mode: str
    tensile_strength_mpa: float
    coefficient: float
    source_id: str
    table_id: str
    printed_page: int
    pdf_page: int
    notes: str


_TABLE_3_4_KEYWAY = {
    ("bending", 500.0): 1.50,
    ("bending", 750.0): 1.75,
    ("bending", 1000.0): 2.00,
    ("torsion", 600.0): 1.50,
    ("torsion", 700.0): 1.60,
    ("torsion", 800.0): 1.70,
    ("torsion", 900.0): 1.80,
    ("torsion", 1000.0): 1.90,
}

_TABLE_3_5_SPLINE = {
    400.0: (1.35, 2.10, 1.40),
    500.0: (1.45, 2.25, 1.43),
    600.0: (1.55, 2.36, 1.46),
    700.0: (1.60, 2.45, 1.49),
    800.0: (1.65, 2.55, 1.52),
    900.0: (1.70, 2.65, 1.55),
    1000.0: (1.72, 2.70, 1.58),
    1200.0: (1.75, 2.80, 1.60),
}


def select_shaft_keyway_effective_stress_concentration(
    stress_mode: str,
    tensile_strength_mpa: float,
) -> ShaftNotchCoefficient:
    """Lookup Appendix Table 3-4 for a shaft keyway.

    The textbook table provides only selected material-strength columns.
    A missing cell means no value is supplied; do not interpolate.
    """
    if stress_mode not in ("bending", "torsion"):
        raise ValueError("stress_mode must be 'bending' or 'torsion'")
    key = (stress_mode, float(tensile_strength_mpa))
    if key not in _TABLE_3_4_KEYWAY:
        raise ValueError("no exact Table 3-4 value for this stress mode and tensile strength")
    return ShaftNotchCoefficient(
        "shaft_keyway", stress_mode, float(tensile_strength_mpa),
        _TABLE_3_4_KEYWAY[key], "BK-MD11-1to4", "附表3-4", 45, 49,
        "Nominal stress is calculated using the net cross-section after deducting the keyway."
    )


def select_external_spline_effective_stress_concentration(
    stress_mode: str,
    tensile_strength_mpa: float,
    *,
    spline_tooth_form: str = "rectangular",
) -> ShaftNotchCoefficient:
    """Lookup Appendix Table 3-5 for external splines.

    spline_tooth_form is 'rectangular' or 'involute'; exact strength columns only.
    """
    if stress_mode not in ("bending", "torsion"):
        raise ValueError("stress_mode must be 'bending' or 'torsion'")
    if spline_tooth_form not in ("rectangular", "involute"):
        raise ValueError("spline_tooth_form must be 'rectangular' or 'involute'")
    strength = float(tensile_strength_mpa)
    if strength not in _TABLE_3_5_SPLINE:
        raise ValueError("no exact Table 3-5 column for this tensile strength")
    k_sigma, k_tau_rect, k_tau_inv = _TABLE_3_5_SPLINE[strength]
    if stress_mode == "bending":
        value = k_sigma
    elif spline_tooth_form == "rectangular":
        value = k_tau_rect
    else:
        value = k_tau_inv
    return ShaftNotchCoefficient(
        "external_spline", stress_mode, strength, value,
        "BK-MD11-1to4", "附表3-5", 45, 49,
        f"External spline; tooth form: {spline_tooth_form}."
    )
