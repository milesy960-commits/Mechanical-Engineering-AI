"""Preliminary chart-digitized shaft size and surface-quality factors.

Source: 《机械设计》第十一版, Appendix Figures 3-2, 3-3 and 3-4,
printed pages 46–47 (PDF physical pages 50–51).

All values in this module are approximate raster-chart readings. Queries require
allow_approximate=True and results carry a review warning. No extrapolation.
"""
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class ShaftSizeFactor:
    factor_type: str
    geometry: str
    characteristic_size_mm: float
    hollow_ratio: float
    value: float
    source_id: str
    figure_id: str
    printed_page: int
    pdf_page: int
    estimated_absolute_uncertainty: float
    engineering_use_requires_review: bool = True


@dataclass(frozen=True)
class ShaftSurfaceQualityFactor:
    surface_finish: str
    stress_mode: str
    tensile_strength_mpa: float
    value: float
    source_id: str
    figure_id: str
    printed_page: int
    pdf_page: int
    estimated_absolute_uncertainty: float
    is_textbook_approximation: bool = False
    engineering_use_requires_review: bool = True


_EPS_SIGMA = {
    # Figure 3-2 icons are retained as neutral geometry identifiers:
    # diamond, circular and square cross-section symbols.
    "diamond_icon_section": (
        (0, 1.20), (20, 1.20), (25, 1.20), (30, 1.02), (40, 0.85),
        (60, 0.73), (80, 0.67), (100, 0.64), (120, 0.62), (140, 0.60),
    ),
    "circular_icon_section": (
        (0, 1.00), (20, 1.00), (25, 0.95), (30, 0.88), (40, 0.78),
        (60, 0.69), (80, 0.64), (100, 0.61), (120, 0.59), (140, 0.58),
    ),
    "square_icon_section": (
        (0, 0.88), (20, 0.88), (25, 0.84), (30, 0.77), (40, 0.69),
        (60, 0.63), (80, 0.60), (100, 0.58), (120, 0.57), (140, 0.56),
    ),
}
_EPS_TAU_SOLID = (
    (0, 1.00), (20, 1.00), (30, 0.92), (40, 0.86), (60, 0.82),
    (80, 0.80), (100, 0.78), (120, 0.77), (140, 0.76),
)
_EPS_TAU_HOLLOW = {0.6: 0.90, 0.7: 0.86, 0.8: 0.82, 0.9: 0.79}

_BETA_SIGMA = {
    "polished": ((400, 1.00), (600, 1.00), (800, 1.00), (1000, 1.00), (1200, 1.00), (1400, 1.00)),
    "ground": ((400, 0.98), (600, 0.958), (800, 0.938), (1000, 0.917), (1200, 0.898), (1400, 0.88)),
    "fine_turned": ((400, 0.947), (600, 0.907), (800, 0.869), (1000, 0.851), (1200, 0.82), (1400, 0.80)),
    "rough_turned": ((400, 0.912), (600, 0.856), (800, 0.802), (1000, 0.747), (1200, 0.694), (1400, 0.60)),
    "unmachined": ((400, 0.807), (600, 0.672), (800, 0.573), (1000, 0.493), (1200, 0.43), (1400, 0.32)),
}


def _linear_lookup(points, x: float) -> float:
    if x < points[0][0] or x > points[-1][0]:
        raise ValueError("input is outside the plotted chart range; extrapolation is disabled")
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        if x == x0:
            return float(y0)
        if x <= x1:
            f = (x - x0) / (x1 - x0)
            return float(y0 + f * (y1 - y0))
    return float(points[-1][1])


def lookup_shaft_bending_size_factor(
    geometry: str,
    characteristic_size_mm: float,
    *,
    allow_approximate: bool = False,
) -> ShaftSizeFactor:
    """Read εσ from Figure 3-2 for the illustrated cross-section icon."""
    if not allow_approximate:
        raise ValueError("Figure 3-2 is chart-digitized; pass allow_approximate=True after review")
    if geometry not in _EPS_SIGMA:
        raise ValueError("geometry must match a Figure 3-2 icon identifier")
    if not isfinite(characteristic_size_mm):
        raise ValueError("characteristic_size_mm must be finite")
    value = _linear_lookup(_EPS_SIGMA[geometry], float(characteristic_size_mm))
    return ShaftSizeFactor(
        "bending_size_shape", geometry, float(characteristic_size_mm), 0.0,
        value, "BK-MD11-1to4", "附图3-2", 46, 50, 0.03
    )


def lookup_shaft_torsional_size_factor(
    outer_diameter_mm: float,
    *,
    hollow_ratio: float = 0.0,
    allow_approximate: bool = False,
) -> ShaftSizeFactor:
    """Read ετ from Figure 3-3 for a circular solid/hollow shaft."""
    if not allow_approximate:
        raise ValueError("Figure 3-3 is chart-digitized; pass allow_approximate=True after review")
    if not isfinite(outer_diameter_mm) or outer_diameter_mm < 0:
        raise ValueError("outer_diameter_mm must be finite and >= 0")
    if not isfinite(hollow_ratio) or not 0 <= hollow_ratio < 1:
        raise ValueError("hollow_ratio must satisfy 0 <= d/D < 1")
    if hollow_ratio == 0:
        value = _linear_lookup(_EPS_TAU_SOLID, float(outer_diameter_mm))
    else:
        if hollow_ratio not in _EPS_TAU_HOLLOW:
            raise ValueError("hollow ratio must match a dashed Figure 3-3 label: 0.6, 0.7, 0.8 or 0.9")
        if outer_diameter_mm > 140:
            raise ValueError("outer diameter exceeds the Figure 3-3 plotted range")
        value = _EPS_TAU_HOLLOW[hollow_ratio]
    return ShaftSizeFactor(
        "torsional_size", "circular_shaft", float(outer_diameter_mm),
        float(hollow_ratio), value, "BK-MD11-1to4", "附图3-3", 46, 50, 0.03
    )


def lookup_steel_surface_quality_factor(
    surface_finish: str,
    tensile_strength_mpa: float,
    *,
    stress_mode: str = "bending",
    allow_approximate: bool = False,
) -> ShaftSurfaceQualityFactor:
    """Read βσ from Figure 3-4; βτ may use the textbook approximation βτ≈βσ."""
    if not allow_approximate:
        raise ValueError("Figure 3-4 is chart-digitized; pass allow_approximate=True after review")
    if stress_mode not in ("bending", "torsion"):
        raise ValueError("stress_mode must be 'bending' or 'torsion'")
    if surface_finish not in _BETA_SIGMA:
        raise ValueError("unsupported surface finish")
    if not isfinite(tensile_strength_mpa):
        raise ValueError("tensile_strength_mpa must be finite")
    value = _linear_lookup(_BETA_SIGMA[surface_finish], float(tensile_strength_mpa))
    return ShaftSurfaceQualityFactor(
        surface_finish, stress_mode, float(tensile_strength_mpa), value,
        "BK-MD11-1to4", "附图3-4", 47, 51, 0.03,
        stress_mode == "torsion", True
    )
