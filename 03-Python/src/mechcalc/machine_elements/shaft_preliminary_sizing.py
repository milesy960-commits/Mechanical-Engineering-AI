"""Preliminary shaft diameter sizing from textbook Chapter 15, Table 15-3.

These are first-pass torsional sizing equations, not final bending/fatigue checks.
The designer must explicitly choose an allowable torsional shear stress within
the Table 15-3 material range based on the stated operating conditions.
"""
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class ShaftTorsionSizingResult:
    material_group: str
    allowable_torsional_shear_mpa: float | None
    coefficient_a0: float
    power_kw: float
    speed_rpm: float
    hollow_ratio: float
    base_minimum_diameter_mm: float
    keyway_allowance_percent: float
    adjusted_minimum_diameter_mm: float
    source_id: str
    table_id: str
    printed_page: int
    pdf_page: int


_TABLE_15_3 = {
    "Q235A_20": (15.0, 25.0, 386, 389),
    "Q275_35": (20.0, 35.0, 386, 389),
    "45": (25.0, 45.0, 386, 389),
    "40Cr_35SiMn_38SiMnMo_30Cr13": (35.0, 55.0, 386, 389),
}

_TABLE_15_3_A0 = {
    "Q235A_20": (126, 149), "Q275_35": (112, 135), "45": (103, 126),
    "40Cr_35SiMn_38SiMnMo_30Cr13": (97, 112),
}


def calculate_preliminary_shaft_diameter(
    material_group: str,
    allowable_torsional_shear_mpa: float | None,
    power_kw: float,
    speed_rpm: float,
    *,
    hollow_ratio: float = 0.0,
    keyway_count: int = 0,
    keyway_allowance_percent: float = 0.0,
    coefficient_a0: float | None = None,
) -> ShaftTorsionSizingResult:
    """Calculate minimum shaft diameter by textbook Eqs. (15-2)/(15-3).

    Solid shaft: d >= A0*cuberoot(P/n)
    Hollow shaft: d >= A0*cuberoot(P/(n*(1-beta**4)))
    A0 = cuberoot(9_550_000/(0.2*[tau_T]))

    Keyway diameter allowances are taken from the text: for d>100 mm,
    one/two keyways use 3%/7%; for d<=100 mm, one keyway uses 5–7%
    and two keyways use 10–15%. The chosen percentage is explicit input.
    """
    if material_group not in _TABLE_15_3:
        raise ValueError("unsupported Table 15-3 material group")
    tau_min, tau_max, _, _ = _TABLE_15_3[material_group]
    if coefficient_a0 is not None:
        lo, hi = _TABLE_15_3_A0[material_group]
        if allowable_torsional_shear_mpa is not None or not isfinite(coefficient_a0) or not lo <= coefficient_a0 <= hi:
            raise ValueError(f"select only one basis; Table 15-3 A0 must be within {lo}–{hi}")
    elif allowable_torsional_shear_mpa is None or not isfinite(allowable_torsional_shear_mpa) or not tau_min <= allowable_torsional_shear_mpa <= tau_max:
        raise ValueError(
            f"allowable_torsional_shear_mpa must be within {tau_min}–{tau_max} MPa "
            "for the selected Table 15-3 material group"
        )
    if not isfinite(power_kw) or power_kw <= 0:
        raise ValueError("power_kw must be finite and > 0")
    if not isfinite(speed_rpm) or speed_rpm <= 0:
        raise ValueError("speed_rpm must be finite and > 0")
    if not isfinite(hollow_ratio) or not 0 <= hollow_ratio < 1:
        raise ValueError("hollow_ratio must satisfy 0 <= beta < 1")
    if keyway_count not in (0, 1, 2):
        raise ValueError("keyway_count must be 0, 1 or 2")

    if keyway_count == 0:
        if keyway_allowance_percent != 0:
            raise ValueError("keyway allowance must be zero when no keyway is present")
    else:
        if not isfinite(keyway_allowance_percent):
            raise ValueError("keyway_allowance_percent must be finite")
        # The applicable range depends on the unadjusted diameter. Validate below.
    a0 = coefficient_a0 if coefficient_a0 is not None else (9_550_000.0 / (0.2 * allowable_torsional_shear_mpa)) ** (1.0 / 3.0)
    beta_factor = 1.0 - hollow_ratio**4
    base_diameter = a0 * (power_kw / (speed_rpm * beta_factor)) ** (1.0 / 3.0)

    if keyway_count == 0:
        allowance = 0.0
    elif base_diameter > 100.0:
        expected = 3.0 if keyway_count == 1 else 7.0
        if abs(keyway_allowance_percent - expected) > 1e-9:
            raise ValueError(
                f"for d>100 mm and {keyway_count} keyway(s), textbook allowance is {expected}%"
            )
        allowance = expected
    elif keyway_count == 1:
        if not 5.0 <= keyway_allowance_percent <= 7.0:
            raise ValueError("for d<=100 mm and one keyway, allowance must be 5–7%")
        allowance = keyway_allowance_percent
    else:
        if not 10.0 <= keyway_allowance_percent <= 15.0:
            raise ValueError("for d<=100 mm and two keyways, allowance must be 10–15%")
        allowance = keyway_allowance_percent

    adjusted = base_diameter * (1.0 + allowance / 100.0)
    return ShaftTorsionSizingResult(
        material_group, allowable_torsional_shear_mpa, a0,
        power_kw, speed_rpm, hollow_ratio, base_diameter,
        allowance, adjusted, "BK-MD11-1to4", "表15-3", 386, 389
    )
