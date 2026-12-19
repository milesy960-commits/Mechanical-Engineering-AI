"""Theoretical elastic stress concentration factors from Chapter 3 tables.

Exact-grid lookups only. These alpha factors are NOT fatigue-effective factors;
do not pass them directly as K_sigma/K_tau in the Chapter 15 fatigue equations.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class TheoreticalStressConcentration:
    geometry: str
    stress_mode: str
    geometry_ratio_1: float
    geometry_ratio_2: float
    alpha: float
    source_id: str
    table_id: str
    printed_page: int
    pdf_page: int
    status: str = "theoretical_not_fatigue_effective"


_SHOULDER_BENDING_COLUMNS = (">2", 2.00, 1.50, 1.30, 1.20, 1.10, 1.05, 1.03, 1.02, 1.01)
_SHOULDER_BENDING = {
    0.04: (2.83, 2.79, 2.74, 2.70, 2.61, 2.45, 2.22, 2.02, 1.88, 1.66),
    0.10: (1.99, 1.98, 1.96, 1.92, 1.89, 1.81, 1.70, 1.61, 1.53, 1.41),
    0.15: (1.75, 1.74, 1.72, 1.70, 1.69, 1.63, 1.56, 1.49, 1.42, 1.33),
    0.20: (1.61, 1.59, 1.58, 1.57, 1.56, 1.51, 1.46, 1.40, 1.34, 1.27),
    0.25: (1.49, 1.48, 1.47, 1.46, 1.45, 1.42, 1.38, 1.34, 1.29, 1.23),
    0.30: (1.41, 1.41, 1.40, 1.39, 1.38, 1.36, 1.33, 1.29, 1.24, 1.21),
}
_SHOULDER_TORSION_COLUMNS = (">2", 2.00, 1.30, 1.20, 1.10, 1.05, 1.02, 1.01)
_SHOULDER_TORSION = {
    0.04: (1.97, 1.93, 1.89, 1.85, 1.74, 1.61, 1.45, 1.33),
    0.10: (1.52, 1.51, 1.48, 1.46, 1.41, 1.35, 1.27, 1.20),
    0.15: (1.39, 1.38, 1.37, 1.35, 1.32, 1.27, 1.21, 1.16),
    0.20: (1.32, 1.31, 1.30, 1.28, 1.26, 1.22, 1.18, 1.14),
    0.25: (1.27, 1.26, 1.25, 1.24, 1.22, 1.19, 1.16, 1.13),
    0.30: (1.22, 1.22, 1.21, 1.20, 1.19, 1.17, 1.15, 1.12),
}
_HOLE_BENDING = {0.00: 3.00, 0.05: 2.46, 0.10: 2.25, 0.15: 2.13, 0.20: 2.03, 0.25: 1.96, 0.30: 1.89}
_HOLE_TORSION = {0.00: 2.00, 0.05: 1.78, 0.10: 1.66, 0.15: 1.57, 0.20: 1.50, 0.25: 1.46, 0.30: 1.42}


def _ratio_column(columns, diameter_ratio: float):
    if diameter_ratio > 2.0:
        column = ">2"
    else:
        column = float(diameter_ratio)
    if column not in columns:
        raise ValueError("diameter ratio is not an exact Table 3-2 column; interpolation disabled")
    return columns.index(column)


def select_shaft_shoulder_theoretical_stress_concentration(
    stress_mode: str,
    fillet_radius_to_small_diameter: float,
    large_to_small_diameter_ratio: float,
) -> TheoreticalStressConcentration:
    """Exact lookup of Appendix Table 3-2 for a stepped-shaft shoulder fillet."""
    if stress_mode not in ("bending", "torsion"):
        raise ValueError("stress_mode must be 'bending' or 'torsion'")
    r_ratio = float(fillet_radius_to_small_diameter)
    d_ratio = float(large_to_small_diameter_ratio)
    if stress_mode == "bending":
        columns, table = _SHOULDER_BENDING_COLUMNS, _SHOULDER_BENDING
    else:
        columns, table = _SHOULDER_TORSION_COLUMNS, _SHOULDER_TORSION
    if r_ratio not in table:
        raise ValueError("fillet radius ratio is not an exact Table 3-2 row; interpolation disabled")
    col_index = _ratio_column(columns, d_ratio)
    return TheoreticalStressConcentration(
        "shaft_shoulder_fillet", stress_mode, r_ratio, d_ratio,
        table[r_ratio][col_index], "BK-MD11-1to4", "附表3-2", 43, 47
    )


def select_transverse_hole_theoretical_stress_concentration(
    stress_mode: str,
    hole_diameter_to_shaft_diameter: float,
) -> TheoreticalStressConcentration:
    """Exact lookup of Appendix Table 3-3 for a transverse shaft hole."""
    if stress_mode not in ("bending", "torsion"):
        raise ValueError("stress_mode must be 'bending' or 'torsion'")
    ratio = float(hole_diameter_to_shaft_diameter)
    table = _HOLE_BENDING if stress_mode == "bending" else _HOLE_TORSION
    if ratio not in table:
        raise ValueError("hole ratio is not an exact Table 3-3 row; interpolation disabled")
    return TheoreticalStressConcentration(
        "shaft_transverse_hole", stress_mode, ratio, 0.0, table[ratio],
        "BK-MD11-1to4", "附表3-3", 44, 48
    )
