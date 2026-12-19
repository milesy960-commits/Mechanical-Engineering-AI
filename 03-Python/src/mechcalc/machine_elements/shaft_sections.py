"""Elastic section properties for shaft cross-sections in Table 15-4.

Enabled forms: solid/hollow circular, one-keyway, two-opposed-keyway and transverse-hole circular shafts. Spline section remains documented but disabled pending independent geometry/meaning verification.
"""
from dataclasses import dataclass
from math import isfinite, pi


@dataclass(frozen=True)
class ShaftSectionModuli:
    bending_section_modulus_m3: float
    torsional_section_modulus_m3: float
    section_type: str
    outer_diameter_m: float
    inner_diameter_m: float | None
    source_id: str
    table_id: str
    printed_page: int
    pdf_page: int


def calculate_solid_circular_section_moduli(
    diameter_m: float,
) -> ShaftSectionModuli:
    if not isfinite(diameter_m) or diameter_m <= 0:
        raise ValueError("diameter_m must be finite and > 0")
    w = pi * diameter_m**3 / 32.0
    wt = pi * diameter_m**3 / 16.0
    return ShaftSectionModuli(
        w, wt, "solid_circular", diameter_m, None,
        "BK-MD11-1to4", "表15-4", 390, 393
    )


def calculate_hollow_circular_section_moduli(
    outer_diameter_m: float,
    inner_diameter_m: float,
) -> ShaftSectionModuli:
    if not isfinite(outer_diameter_m) or outer_diameter_m <= 0:
        raise ValueError("outer_diameter_m must be finite and > 0")
    if not isfinite(inner_diameter_m) or inner_diameter_m < 0:
        raise ValueError("inner_diameter_m must be finite and >= 0")
    if inner_diameter_m >= outer_diameter_m:
        raise ValueError("inner_diameter_m must be < outer_diameter_m")
    beta = inner_diameter_m / outer_diameter_m
    factor = 1.0 - beta**4
    w = pi * outer_diameter_m**3 / 32.0 * factor
    wt = pi * outer_diameter_m**3 / 16.0 * factor
    return ShaftSectionModuli(
        w, wt, "hollow_circular", outer_diameter_m, inner_diameter_m,
        "BK-MD11-1to4", "表15-4", 390, 393
    )


def calculate_keyway_shaft_section_moduli(
    diameter_m: float,
    keyway_width_m: float,
    keyway_depth_m: float,
    *,
    keyway_count: int = 1,
) -> ShaftSectionModuli:
    """Table 15-4 approximate section moduli for one or two opposed keyways.

    One keyway:
      W  = pi*d^3/32 - b*t*(d-t)^2/(2*d)
      WT = pi*d^3/16 - b*t*(d-t)^2/(2*d)
    Two opposed keyways use twice the subtraction term (denominator d).
    """
    for name, value in (
        ("diameter_m", diameter_m),
        ("keyway_width_m", keyway_width_m),
        ("keyway_depth_m", keyway_depth_m),
    ):
        if not isfinite(value) or value <= 0:
            raise ValueError(f"{name} must be finite and > 0")
    if keyway_count not in (1, 2):
        raise ValueError("keyway_count must be 1 or 2 opposed keyways")
    if keyway_width_m >= diameter_m or keyway_depth_m >= diameter_m:
        raise ValueError("keyway width and depth must each be < shaft diameter")
    base_w = pi * diameter_m**3 / 32.0
    base_wt = pi * diameter_m**3 / 16.0
    divisor = 2.0 * diameter_m if keyway_count == 1 else diameter_m
    reduction = (
        keyway_width_m * keyway_depth_m
        * (diameter_m - keyway_depth_m)**2 / divisor
    )
    w = base_w - reduction
    wt = base_wt - reduction
    if w <= 0 or wt <= 0:
        raise ValueError("keyway geometry produces non-positive section modulus")
    section_type = "single_keyway" if keyway_count == 1 else "two_opposed_keyways"
    return ShaftSectionModuli(
        w, wt, section_type, diameter_m, None,
        "BK-MD11-1to4", "表15-4", 390, 393
    )


def calculate_transverse_hole_shaft_section_moduli(
    diameter_m: float,
    hole_diameter_m: float,
) -> ShaftSectionModuli:
    """Table 15-4 approximate section moduli for a transverse cross-hole.

    W  = pi*d^3/32 * (1 - 1.54*d1/d)
    WT = pi*d^3/16 * (1 - d1/d)
    """
    if not isfinite(diameter_m) or diameter_m <= 0:
        raise ValueError("diameter_m must be finite and > 0")
    if not isfinite(hole_diameter_m) or hole_diameter_m <= 0:
        raise ValueError("hole_diameter_m must be finite and > 0")
    if hole_diameter_m >= diameter_m:
        raise ValueError("hole_diameter_m must be < shaft diameter")
    w_factor = 1.0 - 1.54 * hole_diameter_m / diameter_m
    wt_factor = 1.0 - hole_diameter_m / diameter_m
    if w_factor <= 0 or wt_factor <= 0:
        raise ValueError("hole diameter is outside Table 15-4 formula range")
    w = pi * diameter_m**3 / 32.0 * w_factor
    wt = pi * diameter_m**3 / 16.0 * wt_factor
    return ShaftSectionModuli(
        w, wt, "transverse_hole", diameter_m, None,
        "BK-MD11-1to4", "表15-4", 390, 393
    )


def calculate_spline_shaft_section_moduli(
    minor_diameter_m: float,
    major_diameter_m: float,
    spline_count: int,
    tooth_width_m: float,
) -> ShaftSectionModuli:
    """Table 15-4 spline-shaft section moduli.

    W  = [pi*d^4 + (D-d)*(D+d)^2*z*b] / (32*D)
    WT = [pi*d^4 + (D-d)*(D+d)^2*z*b] / (16*D)

    d is the spline minor diameter, D the major diameter, z the spline
    count, and b the tooth width. This is the tabulated idealized formula;
    spline-root stress concentration is not included.
    """
    for name, value in (
        ("minor_diameter_m", minor_diameter_m),
        ("major_diameter_m", major_diameter_m),
        ("tooth_width_m", tooth_width_m),
    ):
        if not isfinite(value) or value <= 0:
            raise ValueError(f"{name} must be finite and > 0")
    if major_diameter_m <= minor_diameter_m:
        raise ValueError("major_diameter_m must be > minor_diameter_m")
    if not isinstance(spline_count, int) or isinstance(spline_count, bool) or spline_count <= 0:
        raise ValueError("spline_count must be a positive integer")
    if tooth_width_m >= major_diameter_m - minor_diameter_m:
        raise ValueError("tooth_width_m must be less than the spline radial height")
    numerator = (
        pi * minor_diameter_m**4
        + (major_diameter_m - minor_diameter_m)
        * (major_diameter_m + minor_diameter_m)**2
        * spline_count * tooth_width_m
    )
    w = numerator / (32.0 * major_diameter_m)
    wt = numerator / (16.0 * major_diameter_m)
    if w <= 0 or wt <= 0:
        raise ValueError("spline geometry produces non-positive section modulus")
    return ShaftSectionModuli(
        w, wt, "spline_shaft", major_diameter_m, minor_diameter_m,
        "BK-MD11-1to4", "表15-4", 390, 393
    )
