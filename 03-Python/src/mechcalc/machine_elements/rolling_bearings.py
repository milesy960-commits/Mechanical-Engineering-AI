"""Rolling-bearing load, rating-life and static-capacity calculations.

Source: 《机械设计》第十一版, Chapter 13, printed pages 335–340
(PDF physical pages 338–343). Catalogue ratings C/C0 remain explicit inputs.
"""
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class BearingDynamicFactors:
    bearing_type: str
    axial_to_radial_load_ratio: float
    axial_to_static_capacity_ratio: float
    e_limit: float
    X: float
    Y: float
    source_id: str
    table_id: str
    printed_page: int
    pdf_page: int


@dataclass(frozen=True)
class BearingLoadFactorRange:
    load_condition: str
    minimum: float
    maximum: float
    source_id: str
    table_id: str
    printed_page: int
    pdf_page: int


@dataclass(frozen=True)
class BearingLifeResult:
    adjusted_dynamic_capacity_n: float
    basic_rating_life_million_revolutions: float
    basic_rating_life_hours: float
    life_exponent: float
    reliability_basis: str
    source_id: str
    equation_id: str
    printed_page: int
    pdf_page: int


@dataclass(frozen=True)
class BearingStaticRequirement:
    bearing_category: str
    operating_condition: str
    minimum_static_safety_factor: float
    strictly_greater: bool
    source_id: str
    table_id: str
    printed_page: int
    pdf_page: int


@dataclass(frozen=True)
class BearingStaticCheck:
    static_equivalent_load_n: float
    basic_static_capacity_n: float
    static_safety_factor: float
    required_minimum: float
    strictly_greater: bool
    passes: bool


_TEMPERATURE_FACTORS = {
    125: 0.95, 150: 0.90, 175: 0.85, 200: 0.80,
    225: 0.75, 250: 0.70, 300: 0.60, 350: 0.50,
}
_DEEP_GROOVE_FA_C0 = (0.025, 0.040, 0.070, 0.130, 0.250, 0.500)
_DEEP_GROOVE_E = (0.22, 0.24, 0.27, 0.31, 0.37, 0.44)
_DEEP_GROOVE_Y = (2.0, 1.8, 1.6, 1.4, 1.2, 1.0)


def _validate_nonnegative(name: str, value: float) -> None:
    if not isfinite(value) or value < 0:
        raise ValueError(f"{name} must be finite and >= 0")


def _validate_positive(name: str, value: float) -> None:
    if not isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be finite and > 0")


def _linear_interpolate(xs, ys, x: float) -> float:
    if x < xs[0] or x > xs[-1]:
        raise ValueError("value is outside the Table 13-5 range; extrapolation is disabled")
    for i in range(len(xs) - 1):
        if x == xs[i]:
            return float(ys[i])
        if x <= xs[i + 1]:
            fraction = (x - xs[i]) / (xs[i + 1] - xs[i])
            return float(ys[i] + fraction * (ys[i + 1] - ys[i]))
    return float(ys[-1])


def select_deep_groove_ball_dynamic_factors(
    radial_load_n: float,
    axial_load_n: float,
    basic_static_capacity_n: float,
) -> BearingDynamicFactors:
    """Select X/Y/e for 60000-series deep-groove ball bearings, Table 13-5.

    For Fa=0, X=1 and Y=0. For Fa>0, e and Y are linearly interpolated by
    Fa/C0 using the table's six listed points. No extrapolation is performed.
    """
    _validate_nonnegative("radial_load_n", radial_load_n)
    _validate_nonnegative("axial_load_n", axial_load_n)
    _validate_positive("basic_static_capacity_n", basic_static_capacity_n)
    if radial_load_n == 0 and axial_load_n == 0:
        raise ValueError("at least one bearing load component must be > 0")
    if radial_load_n == 0 and axial_load_n > 0:
        raise ValueError("pure axial load requires a thrust-bearing-specific model")
    ratio = axial_load_n / radial_load_n if radial_load_n else 0.0
    fa_c0 = axial_load_n / basic_static_capacity_n
    if axial_load_n == 0:
        e_limit, x_factor, y_factor = 0.0, 1.0, 0.0
    else:
        e_limit = _linear_interpolate(_DEEP_GROOVE_FA_C0, _DEEP_GROOVE_E, fa_c0)
        if ratio <= e_limit:
            x_factor, y_factor = 1.0, 0.0
        else:
            x_factor = 0.56
            y_factor = _linear_interpolate(_DEEP_GROOVE_FA_C0, _DEEP_GROOVE_Y, fa_c0)
    return BearingDynamicFactors(
        "deep_groove_ball_60000", ratio, fa_c0, e_limit, x_factor, y_factor,
        "BK-MD11-1to4", "表13-5", 336, 339
    )


def calculate_bearing_dynamic_equivalent_load(
    radial_load_n: float,
    axial_load_n: float,
    radial_factor_X: float,
    axial_factor_Y: float,
    load_factor_fd: float,
) -> float:
    """Calculate P=fd*(X*Fr+Y*Fa), textbook Eq. (13-8a)."""
    _validate_nonnegative("radial_load_n", radial_load_n)
    _validate_nonnegative("axial_load_n", axial_load_n)
    _validate_positive("radial_factor_X", radial_factor_X)
    _validate_nonnegative("axial_factor_Y", axial_factor_Y)
    _validate_positive("load_factor_fd", load_factor_fd)
    if radial_load_n == 0 and axial_load_n == 0:
        raise ValueError("at least one bearing load component must be > 0")
    return load_factor_fd * (
        radial_factor_X * radial_load_n + axial_factor_Y * axial_load_n
    )


def select_bearing_load_factor_range(
    load_condition: str,
) -> BearingLoadFactorRange:
    """Return Table 13-6 fd range; user must select a value for the actual load."""
    ranges = {
        "no_or_light_impact": (1.0, 1.2),
        "medium_impact_or_inertia": (1.2, 1.8),
        "heavy_impact": (1.8, 3.0),
    }
    if load_condition not in ranges:
        raise ValueError("unsupported load condition")
    lo, hi = ranges[load_condition]
    return BearingLoadFactorRange(
        load_condition, lo, hi, "BK-MD11-1to4", "表13-6", 337, 340
    )


def select_bearing_temperature_factor(operating_temperature_c: float) -> float:
    """Return Table 13-4 ft; temperatures <=120 C use ft=1.0."""
    if not isfinite(operating_temperature_c):
        raise ValueError("operating_temperature_c must be finite")
    if operating_temperature_c <= 120:
        return 1.0
    temperature = int(operating_temperature_c)
    if temperature != operating_temperature_c or temperature not in _TEMPERATURE_FACTORS:
        raise ValueError("temperature must be <=120 C or an exact Table 13-4 point")
    return _TEMPERATURE_FACTORS[temperature]


def calculate_bearing_basic_rating_life(
    basic_dynamic_capacity_n: float,
    dynamic_equivalent_load_n: float,
    speed_rpm: float,
    *,
    life_exponent: float,
    temperature_factor: float,
) -> BearingLifeResult:
    """Calculate L10 and L10h using Eqs. (13-4)/(13-5), including ft adjustment."""
    _validate_positive("basic_dynamic_capacity_n", basic_dynamic_capacity_n)
    _validate_positive("dynamic_equivalent_load_n", dynamic_equivalent_load_n)
    _validate_positive("speed_rpm", speed_rpm)
    _validate_positive("life_exponent", life_exponent)
    _validate_positive("temperature_factor", temperature_factor)
    adjusted_capacity = basic_dynamic_capacity_n * temperature_factor
    life_mrev = (adjusted_capacity / dynamic_equivalent_load_n) ** life_exponent
    life_hours = (1_000_000.0 / (60.0 * speed_rpm)) * life_mrev
    return BearingLifeResult(
        adjusted_capacity, life_mrev, life_hours, life_exponent,
        "L10 basic rating life: 90% reliability",
        "BK-MD11-1to4", "式(13-4)/(13-5)/(13-7)", 335, 338
    )


def calculate_required_bearing_dynamic_capacity(
    dynamic_equivalent_load_n: float,
    speed_rpm: float,
    required_life_hours: float,
    *,
    life_exponent: float,
    temperature_factor: float,
) -> float:
    """Calculate required catalogue C from Eq. (13-6a), including temperature."""
    _validate_positive("dynamic_equivalent_load_n", dynamic_equivalent_load_n)
    _validate_positive("speed_rpm", speed_rpm)
    _validate_positive("required_life_hours", required_life_hours)
    _validate_positive("life_exponent", life_exponent)
    _validate_positive("temperature_factor", temperature_factor)
    adjusted_required = dynamic_equivalent_load_n * (
        60.0 * speed_rpm * required_life_hours / 1_000_000.0
    ) ** (1.0 / life_exponent)
    return adjusted_required / temperature_factor


def calculate_bearing_static_equivalent_load(
    radial_load_n: float,
    axial_load_n: float,
    radial_static_factor_X0: float,
    axial_static_factor_Y0: float,
) -> float:
    """Calculate P0=X0*Fr+Y0*Fa, textbook Eq. (13-16)."""
    _validate_nonnegative("radial_load_n", radial_load_n)
    _validate_nonnegative("axial_load_n", axial_load_n)
    _validate_nonnegative("radial_static_factor_X0", radial_static_factor_X0)
    _validate_nonnegative("axial_static_factor_Y0", axial_static_factor_Y0)
    if radial_load_n == 0 and axial_load_n == 0:
        raise ValueError("at least one bearing load component must be > 0")
    return radial_static_factor_X0 * radial_load_n + axial_static_factor_Y0 * axial_load_n


def select_bearing_static_safety_requirement(
    bearing_category: str,
    operating_condition: str,
    *,
    impact_magnitude_known: bool = True,
) -> BearingStaticRequirement:
    """Select minimum S0 from Table 13-8 (ball/roller bearing categories)."""
    if bearing_category not in ("ball", "roller"):
        raise ValueError("bearing_category must be 'ball' or 'roller'")
    if operating_condition not in ("steady_high_precision", "normal", "impact"):
        raise ValueError("unsupported operating_condition")
    table = {
        ("ball", "steady_high_precision"): (2.0, False),
        ("ball", "normal"): (1.0, False),
        ("ball", "impact"): (1.5, not impact_magnitude_known),
        ("roller", "steady_high_precision"): (3.0, False),
        ("roller", "normal"): (1.5, False),
        ("roller", "impact"): (3.0, not impact_magnitude_known),
    }
    minimum, strict = table[(bearing_category, operating_condition)]
    return BearingStaticRequirement(
        bearing_category, operating_condition, minimum, strict,
        "BK-MD11-1to4", "表13-8", 340, 343
    )


def check_bearing_static_capacity(
    basic_static_capacity_n: float,
    static_equivalent_load_n: float,
    requirement: BearingStaticRequirement,
) -> BearingStaticCheck:
    """Check C0>=S0*P0 (Eq. 13-17), honoring strict > cases in Table 13-8."""
    _validate_positive("basic_static_capacity_n", basic_static_capacity_n)
    _validate_positive("static_equivalent_load_n", static_equivalent_load_n)
    safety = basic_static_capacity_n / static_equivalent_load_n
    if requirement.strictly_greater:
        passes = safety > requirement.minimum_static_safety_factor
    else:
        passes = safety >= requirement.minimum_static_safety_factor
    return BearingStaticCheck(
        static_equivalent_load_n, basic_static_capacity_n, safety,
        requirement.minimum_static_safety_factor, requirement.strictly_greater,
        passes
    )


def select_angular_contact_ball_dynamic_factors(
    bearing_variant: str,
    radial_load_n: float,
    axial_load_n: float,
) -> BearingDynamicFactors:
    """Select Table 13-5 factors for 70000C/70000AC/70000B angular-contact bearings."""
    variants = {
        "70000C_15deg": (0.44, 1.19, 0.47),
        "70000AC_25deg": (0.41, 0.87, 0.68),
        "70000B_40deg": (0.35, 0.57, 1.14),
    }
    if bearing_variant not in variants:
        raise ValueError("bearing_variant must be 70000C_15deg, 70000AC_25deg or 70000B_40deg")
    _validate_nonnegative("radial_load_n", radial_load_n)
    _validate_nonnegative("axial_load_n", axial_load_n)
    if radial_load_n <= 0:
        raise ValueError("angular-contact ball bearing model requires radial_load_n > 0")
    x_above, y_above, e = variants[bearing_variant]
    ratio = axial_load_n / radial_load_n
    if ratio <= e:
        x_factor, y_factor = 1.0, 0.0
    else:
        x_factor, y_factor = x_above, y_above
    return BearingDynamicFactors(
        bearing_variant, ratio, 0.0, e, x_factor, y_factor,
        "BK-MD11-1to4", "表13-5", 336, 339
    )


def select_paired_ac_ball_dynamic_factors(radial_load_n: float, axial_load_n: float) -> tuple[float, float]:
    """MD11 example 13-3, p.357/PDF360: 70000AC back-to-back or face-to-face
    pair at ONE support; the rating C must be for that pair, not one bearing.
    """
    _validate_positive("radial_load_n", radial_load_n)
    _validate_nonnegative("axial_load_n", axial_load_n)
    return (1.0, 0.92) if axial_load_n / radial_load_n <= 0.68 else (0.67, 1.41)


def select_tapered_roller_dynamic_factors(
    radial_load_n: float,
    axial_load_n: float,
    *,
    e_limit_from_catalog: float,
    Y_factor_from_catalog: float,
) -> BearingDynamicFactors:
    """Select Table 13-5 tapered-roller structure; e and Y are catalogue inputs."""
    _validate_nonnegative("radial_load_n", radial_load_n)
    _validate_nonnegative("axial_load_n", axial_load_n)
    _validate_positive("e_limit_from_catalog", e_limit_from_catalog)
    _validate_positive("Y_factor_from_catalog", Y_factor_from_catalog)
    if radial_load_n <= 0:
        raise ValueError("tapered-roller model requires radial_load_n > 0")
    ratio = axial_load_n / radial_load_n
    if ratio <= e_limit_from_catalog:
        x_factor, y_factor = 1.0, 0.0
    else:
        x_factor, y_factor = 0.40, Y_factor_from_catalog
    return BearingDynamicFactors(
        "tapered_roller_30000", ratio, 0.0, e_limit_from_catalog,
        x_factor, y_factor, "BK-MD11-1to4", "表13-5", 336, 339
    )


def select_self_aligning_bearing_dynamic_factors(
    bearing_type: str,
    radial_load_n: float,
    axial_load_n: float,
    *,
    e_limit_from_catalog: float,
    Y1_from_catalog: float,
    Y2_from_catalog: float,
) -> BearingDynamicFactors:
    """Select Table 13-5 self-aligning bearing form; Y1/Y2/e from bearing manual."""
    x_above = {
        "self_aligning_ball_10000": 0.65,
        "spherical_roller_20000": 0.67,
    }
    if bearing_type not in x_above:
        raise ValueError("unsupported self-aligning bearing type")
    _validate_nonnegative("radial_load_n", radial_load_n)
    _validate_nonnegative("axial_load_n", axial_load_n)
    _validate_positive("e_limit_from_catalog", e_limit_from_catalog)
    _validate_nonnegative("Y1_from_catalog", Y1_from_catalog)
    _validate_nonnegative("Y2_from_catalog", Y2_from_catalog)
    if radial_load_n <= 0:
        raise ValueError("self-aligning bearing model requires radial_load_n > 0")
    ratio = axial_load_n / radial_load_n
    if ratio <= e_limit_from_catalog:
        x_factor, y_factor = 1.0, Y1_from_catalog
    else:
        x_factor, y_factor = x_above[bearing_type], Y2_from_catalog
    return BearingDynamicFactors(
        bearing_type, ratio, 0.0, e_limit_from_catalog,
        x_factor, y_factor, "BK-MD11-1to4", "表13-5", 336, 339
    )
