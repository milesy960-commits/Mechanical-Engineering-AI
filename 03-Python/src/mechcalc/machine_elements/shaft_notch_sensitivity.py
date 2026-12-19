"""Chart-digitized notch-sensitivity q curves from Appendix Figure 3-1.

Important: these are raster-chart estimates, not tabulated exact values.
The function requires allow_approximate=True and returns an explicit review
warning. Do not use these values for design release without independent
engineering review against the source figure.
"""
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class ShaftNotchSensitivity:
    stress_mode: str
    tensile_strength_mpa: float
    fillet_radius_mm: float
    q: float
    source_id: str
    figure_id: str
    printed_page: int
    pdf_page: int
    digitization_method: str
    estimated_absolute_uncertainty: float
    engineering_use_requires_review: bool = True


# Chart axes calibrated from the original page image:
# x: r = 0..4.0 mm; y: q = 0..1.0.
# Control points are traced from Figure 3-1. The 0..1.5 mm region is
# partially obscured by curve labels and is therefore a lower-confidence
# manual reconstruction. y_pixels are measured from the chart's top edge;
# q = 1 - (y_pixel - 48)/812.
_RADII_MM = (
    0.0, 0.0625, 0.125, 0.1875, 0.3125, 0.4375, 0.75, 1.0625,
    1.3125, 1.5625, 1.8125, 2.0625, 2.3125, 2.5625, 2.8125,
    3.0625, 3.3125, 3.5625, 3.8125, 4.0,
)
_CURVE_Y_PIXELS = {
    # Curve labels without parentheses: q_sigma, MPa
    1400.0: (292, 165, 147.5, 136, 121, 113, 100.5, 92, 86.5, 82.5,
             79, 75.5, 73, 70, 68, 67, 65, 64, 63.5, 63),
    980.0:  (454, 282, 262, 248.5, 226, 210, 180.5, 161.5, 149.5, 140.5,
             133, 126, 119.5, 116, 110.5, 107, 104, 103.5, 103.5, 103),
    700.0:  (535, 378, 352.5, 334.5, 304, 283.5, 236, 226, 209.5, 196.5,
             185.5, 179, 173, 166.5, 161, 156, 150, 145, 140, 136.5),
    560.0:  (576, 416.5, 391.5, 373, 342.5, 320.5, 262, 257.5, 239.5, 225.5,
             214, 205, 199, 193, 189, 184.5, 181, 176, 172, 168.5),
    420.0:  (698, 468.5, 447.5, 427.5, 398.5, 376.5, 331.5, 298.5, 277.5, 264,
             253, 244, 236.5, 231, 223, 217, 208, 202, 199, 197.5),
    350.0:  (779, 517.5, 494, 475.5, 445, 419.5, 363, 338.5, 317, 300,
             286, 277, 268, 262, 254.5, 249, 242, 239, 235, 232),
}
# Parenthesized labels in the figure are q_tau strength limits. Each maps to
# the same drawn curve identified by the unparenthesized q_sigma label.
_Q_TAU_TO_CURVE = {
    1250.0: 1400.0,
    840.0: 980.0,
    560.0: 700.0,
    420.0: 560.0,
}


def lookup_steel_notch_sensitivity_q(
    stress_mode: str,
    tensile_strength_mpa: float,
    fillet_radius_mm: float,
    *,
    allow_approximate: bool = False,
) -> ShaftNotchSensitivity:
    """Interpolate a digitized q_sigma or q_tau curve for steel.

    Figure 3-1 uses the unparenthesized strength labels for q_sigma and
    parenthesized labels for q_tau. Radius is in mm. Linear interpolation is
    limited to the plotted 0..4 mm range; no extrapolation is allowed.
    """
    if not allow_approximate:
        raise ValueError(
            "Figure 3-1 values are chart-digitized estimates; pass "
            "allow_approximate=True only after accepting manual review."
        )
    if stress_mode not in ("bending", "torsion"):
        raise ValueError("stress_mode must be 'bending' or 'torsion'")
    if not isfinite(tensile_strength_mpa) or not isfinite(fillet_radius_mm):
        raise ValueError("strength and fillet radius must be finite")
    if fillet_radius_mm < 0 or fillet_radius_mm > 4.0:
        raise ValueError("fillet_radius_mm must be within the plotted 0..4 mm range")

    if stress_mode == "bending":
        curve_strength = float(tensile_strength_mpa)
        if curve_strength not in _CURVE_Y_PIXELS:
            raise ValueError("q_sigma strength must match an unparenthesized Figure 3-1 label")
    else:
        strength = float(tensile_strength_mpa)
        if strength not in _Q_TAU_TO_CURVE:
            raise ValueError("q_tau strength must match a parenthesized Figure 3-1 label")
        curve_strength = _Q_TAU_TO_CURVE[strength]

    y_pixels = _CURVE_Y_PIXELS[curve_strength]
    q_values = tuple(1.0 - (y - 48.0) / 812.0 for y in y_pixels)
    radius = float(fillet_radius_mm)
    if radius == 4.0:
        value = q_values[-1]
    else:
        upper = next(i for i, r in enumerate(_RADII_MM) if r >= radius)
        if _RADII_MM[upper] == radius:
            value = q_values[upper]
        else:
            lower = upper - 1
            r0, r1 = _RADII_MM[lower], _RADII_MM[upper]
            fraction = (radius - r0) / (r1 - r0)
            value = q_values[lower] + fraction * (q_values[upper] - q_values[lower])

    return ShaftNotchSensitivity(
        stress_mode, float(tensile_strength_mpa), radius, value,
        "BK-MD11-1to4", "附图3-1", 45, 49,
        "manual raster digitization with calibrated axes; piecewise-linear interpolation",
        0.03, True
    )
