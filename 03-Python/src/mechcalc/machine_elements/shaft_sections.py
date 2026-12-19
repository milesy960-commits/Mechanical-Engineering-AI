"""Elastic section properties for shaft cross-sections in Table 15-4.

Only solid and hollow circular sections are enabled for calculations here.
Other Table 15-4 forms are recorded in the knowledge base but remain disabled
until their geometry labels and applicability are independently confirmed.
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
