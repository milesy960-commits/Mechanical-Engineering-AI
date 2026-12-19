"""Straight spur-gear strength equations from 《机械设计》第十一版, Chapter 10.

All table-derived factors (KA, KV, K_Fα/K_Fβ, K_Hα/K_Hβ, YFa, YSa,
ZE, ZH, Zε, Yε and allowable stresses) are explicit inputs unless a
source-backed lookup is provided. The module never guesses a factor.
Units: torque N·mm, lengths mm, forces N, stresses MPa (N/mm²).
"""
from dataclasses import dataclass
from math import acos, cos, isfinite, pi, radians, sin, sqrt, tan

from mechcalc.core.chart_digitization import MonotoneCurveTrace


@dataclass(frozen=True)
class SpurGearApplicationFactor:
    load_condition: str
    prime_mover_class: str
    transmission_type: str
    application_factor_KA: float
    is_lower_bound: bool
    source_id: str
    table_id: str
    printed_page: int
    pdf_page: int
    notes: str


@dataclass(frozen=True)
class SpurGearDynamicFactorCurve:
    precision_grade_C: int
    trace: MonotoneCurveTrace
    source_id: str
    figure_id: str
    printed_page: int
    pdf_page: int
    verification_status: str


@dataclass(frozen=True)
class SpurGearDynamicFactorEstimate:
    dynamic_factor_KV: float
    precision_grade_C: int
    pitch_line_velocity_m_s: float
    value_uncertainty: float
    source_id: str
    figure_id: str
    curve_id: str
    printed_page: int
    pdf_page: int
    verification_status: str
    approval_reference: str
    is_extrapolated: bool
    notes: str


def build_spur_gear_dynamic_factor_curve_from_mappings(
    rows,
    *,
    precision_grade_C: int,
) -> SpurGearDynamicFactorCurve:
    """Build one Figure 10-8 KV curve from source-backed rows."""
    if (
        not isinstance(precision_grade_C, int)
        or isinstance(precision_grade_C, bool)
        or precision_grade_C not in range(6, 13)
    ):
        raise ValueError("precision_grade_C must be an integer from 6 through 12")
    selected = [
        row for row in rows
        if int(row["curve_C"]) == precision_grade_C
    ]
    if len(selected) < 2:
        raise ValueError("at least two Figure 10-8 rows are required for the selected grade")
    for row in selected:
        if row["figure_id"] != "图10-8" or row["source_id"] != "BK-MD11-1to4":
            raise ValueError("dynamic-factor rows must match Figure 10-8 source provenance")
        if row["printed_page"] != "207" or row["pdf_page"] != "210":
            raise ValueError("dynamic-factor rows must cite printed page 207 / PDF page 210")
        if "估读" not in row["verification_status"]:
            raise ValueError("Figure 10-8 curve data must retain estimate-only status")
    trace = MonotoneCurveTrace.from_mappings(
        selected,
        x_field="pitch_line_velocity_m_s",
        y_field="dynamic_factor_KV",
        uncertainty_field="provisional_value_uncertainty_KV",
    )
    return SpurGearDynamicFactorCurve(
        precision_grade_C=precision_grade_C,
        trace=trace,
        source_id="BK-MD11-1to4",
        figure_id="图10-8",
        printed_page=207,
        pdf_page=210,
        verification_status="estimate_only",
    )


def estimate_spur_gear_dynamic_factor_from_curve(
    curve: SpurGearDynamicFactorCurve,
    pitch_line_velocity_m_s: float,
) -> SpurGearDynamicFactorEstimate:
    """Interpolate KV within a traced grade curve; extrapolation is disabled."""
    if not isinstance(curve, SpurGearDynamicFactorCurve):
        raise TypeError("curve must be SpurGearDynamicFactorCurve")
    if not isfinite(pitch_line_velocity_m_s) or pitch_line_velocity_m_s < 0:
        raise ValueError("pitch_line_velocity_m_s must be finite and >= 0")
    value = curve.trace.value_at(pitch_line_velocity_m_s)
    uncertainty = curve.trace.uncertainty_at(pitch_line_velocity_m_s)
    return SpurGearDynamicFactorEstimate(
        dynamic_factor_KV=value,
        precision_grade_C=curve.precision_grade_C,
        pitch_line_velocity_m_s=pitch_line_velocity_m_s,
        value_uncertainty=uncertainty,
        source_id=curve.source_id,
        figure_id=curve.figure_id,
        curve_id=f"C={curve.precision_grade_C}",
        printed_page=curve.printed_page,
        pdf_page=curve.pdf_page,
        verification_status="estimate_only",
        approval_reference="",
        is_extrapolated=False,
        notes="Interpolated from Figure 10-8 visual estimates; provisional uncertainty only; not approved for automatic design release.",
    )


@dataclass(frozen=True)
class SpurGearForceComponents:
    tangential_force_n: float
    radial_force_n: float
    normal_force_n: float
    axial_force_n: float
    source_id: str = "BK-MD11-1to4"
    formula_id: str = "齿轮受力分解"
    printed_page: int = 202
    pdf_page: int = 205


@dataclass(frozen=True)
class SpurGearToothFormFactors:
    tooth_count: float
    tooth_form_factor_YFa: float
    stress_correction_factor_YSa: float
    source_id: str
    table_id: str
    printed_page: int
    pdf_page: int
    interpolation: str


@dataclass(frozen=True)
class SpurGearStrengthResult:
    stress_mpa: float
    allowable_stress_mpa: float
    safety_ratio: float
    passes: bool
    source_id: str
    formula_id: str
    printed_page: int
    pdf_page: int


@dataclass(frozen=True)
class SpurGearSizingResult:
    minimum_value_mm: float
    selected_value_mm: float
    sizing_mode: str
    source_id: str
    formula_id: str
    printed_page: int
    pdf_page: int



@dataclass(frozen=True)
class SpurGearFatigueChartDatum:
    """A chart-derived fatigue value with mandatory material and review provenance."""

    value: float
    figure_id: str
    material_key: str
    hardness_value: float
    hardness_scale: str
    quality_grade: str
    source_id: str
    printed_page: int
    pdf_page: int
    verification_status: str
    approval_reference: str
    is_extrapolated: bool = False
    value_uncertainty: float = 0.0
    chart_abscissa_value: float | None = None
    chart_abscissa_quantity: str = ""
    material_condition_key: str = ""
    curve_id: str = ""


def build_spur_gear_fatigue_chart_datum_from_trace(
    trace: MonotoneCurveTrace,
    *,
    chart_abscissa_value: float,
    chart_abscissa_quantity: str,
    figure_id: str,
    material_key: str,
    hardness_value: float,
    hardness_scale: str,
    quality_grade: str,
    source_id: str,
    printed_page: int,
    pdf_page: int,
    material_condition_key: str = "",
    curve_id: str = "",
) -> SpurGearFatigueChartDatum:
    """Interpolate a source-traced chart and return a blocked estimate datum.

    This is the chart-to-calculation connection layer. It preserves the
    interpolation abscissa and propagated chart-value uncertainty, but always
    returns estimate_only with no approval reference. Eq. (10-14) therefore
    rejects it until a separate engineering review explicitly approves the
    datum. The trace itself refuses out-of-domain interpolation by default.
    """
    if not isinstance(trace, MonotoneCurveTrace):
        raise TypeError("trace must be MonotoneCurveTrace")
    _positive("chart datum hardness_value", hardness_value)
    if not chart_abscissa_quantity.strip():
        raise ValueError("chart_abscissa_quantity is required")
    if not figure_id.strip() or not material_key.strip() or not source_id.strip():
        raise ValueError("figure_id, material_key and source_id are required")
    if not hardness_scale.strip() or not quality_grade.strip():
        raise ValueError("hardness_scale and quality_grade are required")
    if printed_page <= 0 or pdf_page <= 0:
        raise ValueError("printed_page and pdf_page must be positive")
    value = trace.value_at(chart_abscissa_value)
    uncertainty = trace.uncertainty_at(chart_abscissa_value)
    return SpurGearFatigueChartDatum(
        value=value,
        figure_id=figure_id,
        material_key=material_key,
        hardness_value=hardness_value,
        hardness_scale=hardness_scale,
        quality_grade=quality_grade,
        source_id=source_id,
        printed_page=printed_page,
        pdf_page=pdf_page,
        verification_status="estimate_only",
        approval_reference="",
        is_extrapolated=False,
        value_uncertainty=uncertainty,
        chart_abscissa_value=chart_abscissa_value,
        chart_abscissa_quantity=chart_abscissa_quantity,
        material_condition_key=material_condition_key,
        curve_id=curve_id,
    )


@dataclass(frozen=True)
class SpurGearFatigueChartSelection:
    """Allowable-stress result plus the exact fatigue-limit/life-factor inputs."""

    allowable_stress: "SpurGearAllowableFatigueStress"
    fatigue_limit_datum: SpurGearFatigueChartDatum
    life_factor_datum: SpurGearFatigueChartDatum


_TOOTH_FORM_Z = (
    17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29,
    30, 35, 40, 45, 50, 60, 70, 80, 90, 100, 150, 200,
)
_TOOTH_FORM_YFA = (
    2.97, 2.91, 2.85, 2.80, 2.76, 2.72, 2.69, 2.65, 2.62, 2.60,
    2.57, 2.55, 2.53, 2.52, 2.45, 2.40, 2.35, 2.32, 2.28, 2.24,
    2.22, 2.20, 2.18, 2.14, 2.12,
)
_TOOTH_FORM_YSA = (
    1.52, 1.53, 1.54, 1.55, 1.56, 1.57, 1.575, 1.58, 1.59, 1.595,
    1.60, 1.61, 1.62, 1.625, 1.65, 1.67, 1.68, 1.70, 1.73, 1.75,
    1.77, 1.78, 1.79, 1.83, 1.865,
)


def _positive(name: str, value: float) -> None:
    if not isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be finite and > 0")



_KA_TABLE_10_2 = {
    "uniform_steady": {
        "electric_motor_or_uniform_turbine": 1.00,
        "steam_engine_gas_engine_hydraulic": 1.10,
        "multi_cylinder_ic_engine": 1.25,
        "single_cylinder_ic_engine": 1.50,
    },
    "slight_impact": {
        "electric_motor_or_uniform_turbine": 1.25,
        "steam_engine_gas_engine_hydraulic": 1.35,
        "multi_cylinder_ic_engine": 1.50,
        "single_cylinder_ic_engine": 1.75,
    },
    "medium_impact": {
        "electric_motor_or_uniform_turbine": 1.50,
        "steam_engine_gas_engine_hydraulic": 1.60,
        "multi_cylinder_ic_engine": 1.75,
        "single_cylinder_ic_engine": 2.00,
    },
    "severe_impact": {
        "electric_motor_or_uniform_turbine": 1.75,
        "steam_engine_gas_engine_hydraulic": 1.85,
        "multi_cylinder_ic_engine": 2.00,
        "single_cylinder_ic_engine": 2.25,
    },
}


def select_spur_gear_application_factor(
    load_condition: str,
    prime_mover_class: str,
    transmission_type: str,
) -> SpurGearApplicationFactor:
    """Lookup Table 10-2 KA; speed increasers use 1.1 times the table value."""
    if load_condition not in _KA_TABLE_10_2:
        raise ValueError("unsupported Table 10-2 load condition")
    if prime_mover_class not in _KA_TABLE_10_2[load_condition]:
        raise ValueError("unsupported Table 10-2 prime-mover class")
    if transmission_type not in ("reducer", "speed_increasing"):
        raise ValueError("transmission_type must be reducer or speed_increasing")
    raw = _KA_TABLE_10_2[load_condition][prime_mover_class]
    value = raw * (1.1 if transmission_type == "speed_increasing" else 1.0)
    lower_bound = load_condition == "severe_impact" and prime_mover_class == "single_cylinder_ic_engine"
    note = (
        "Table states 2.25 or greater; 2.25 is a lower bound and may need to be increased."
        if lower_bound else
        "If external machinery and the gear unit are connected through a flexible coupling, the textbook allows KA to be reduced appropriately; no automatic reduction is applied."
    )
    return SpurGearApplicationFactor(
        load_condition, prime_mover_class, transmission_type, value,
        lower_bound, "BK-MD11-1to4", "表10-2", 205, 208, note
    )


def calculate_spur_gear_force_components(
    torque_nmm: float,
    pitch_diameter_mm: float,
    pressure_angle_deg: float = 20.0,
) -> SpurGearForceComponents:
    """Resolve Ft, Fr and Fn for an external straight spur gear."""
    _positive("torque_nmm", torque_nmm)
    _positive("pitch_diameter_mm", pitch_diameter_mm)
    if not isfinite(pressure_angle_deg) or not 0 < pressure_angle_deg < 45:
        raise ValueError("pressure_angle_deg must be between 0 and 45 degrees")
    alpha = radians(pressure_angle_deg)
    ft = 2.0 * torque_nmm / pitch_diameter_mm
    fr = ft * tan(alpha)
    fn = ft / cos(alpha)
    return SpurGearForceComponents(ft, fr, fn, 0.0)


def calculate_spur_gear_load_factor(
    application_factor_KA: float,
    dynamic_factor_KV: float,
    transverse_load_distribution_factor_Kalpha: float,
    face_load_distribution_factor_Kbeta: float,
) -> float:
    """Calculate K=KA*KV*Kα*Kβ, textbook Eq. (10-2)."""
    values = {
        "application_factor_KA": application_factor_KA,
        "dynamic_factor_KV": dynamic_factor_KV,
        "transverse_load_distribution_factor_Kalpha": transverse_load_distribution_factor_Kalpha,
        "face_load_distribution_factor_Kbeta": face_load_distribution_factor_Kbeta,
    }
    for name, value in values.items():
        _positive(name, value)
    return (
        application_factor_KA * dynamic_factor_KV
        * transverse_load_distribution_factor_Kalpha
        * face_load_distribution_factor_Kbeta
    )



def calculate_spur_gear_bending_load_factor(
    application_factor_KA: float,
    dynamic_factor_KV: float,
    transverse_bending_factor_KFalpha: float,
    face_bending_factor_KFbeta: float,
) -> float:
    """Calculate KF=KA*KV*KFα*KFβ for tooth-root bending fatigue."""
    return calculate_spur_gear_load_factor(
        application_factor_KA, dynamic_factor_KV,
        transverse_bending_factor_KFalpha, face_bending_factor_KFbeta
    )


def calculate_spur_gear_contact_load_factor(
    application_factor_KA: float,
    dynamic_factor_KV: float,
    transverse_contact_factor_KHalpha: float,
    face_contact_factor_KHbeta: float,
) -> float:
    """Calculate KH=KA*KV*KHα*KHβ for tooth-surface contact fatigue."""
    return calculate_spur_gear_load_factor(
        application_factor_KA, dynamic_factor_KV,
        transverse_contact_factor_KHalpha, face_contact_factor_KHbeta
    )


def select_spur_gear_tooth_form_factors(
    tooth_count: float,
) -> SpurGearToothFormFactors:
    """Interpolate Table 10-5 for external standard 20° spur gears.

    Interpolation is linear between the printed integer/reference tooth-count
    rows. No extrapolation below z=17 or above the last finite row z=200.
    """
    _positive("tooth_count", tooth_count)
    if tooth_count < _TOOTH_FORM_Z[0] or tooth_count > _TOOTH_FORM_Z[-1]:
        raise ValueError("tooth_count must be within Table 10-5 range 17–200")
    for index, z in enumerate(_TOOTH_FORM_Z):
        if tooth_count == z:
            return SpurGearToothFormFactors(
                tooth_count, _TOOTH_FORM_YFA[index], _TOOTH_FORM_YSA[index],
                "BK-MD11-1to4", "表10-5", 212, 215, "exact_table_row"
            )
        if tooth_count < z:
            z0, z1 = _TOOTH_FORM_Z[index - 1], z
            t = (tooth_count - z0) / (z1 - z0)
            yfa = _TOOTH_FORM_YFA[index - 1] + t * (
                _TOOTH_FORM_YFA[index] - _TOOTH_FORM_YFA[index - 1]
            )
            ysa = _TOOTH_FORM_YSA[index - 1] + t * (
                _TOOTH_FORM_YSA[index] - _TOOTH_FORM_YSA[index - 1]
            )
            return SpurGearToothFormFactors(
                tooth_count, yfa, ysa, "BK-MD11-1to4",
                "表10-5", 212, 215, "linear_interpolation_between_table_rows"
            )
    raise ValueError("no Table 10-5 factor for this tooth count")


def calculate_spur_gear_zone_factor(
    pressure_angle_deg: float = 20.0,
) -> float:
    """Calculate ZH=sqrt(2/(cos(alpha)*sin(alpha))) for standard spur gears."""
    if not isfinite(pressure_angle_deg) or not 0 < pressure_angle_deg < 45:
        raise ValueError("pressure_angle_deg must be between 0 and 45 degrees")
    alpha = radians(pressure_angle_deg)
    return sqrt(2.0 / (cos(alpha) * sin(alpha)))


def calculate_spur_gear_elastic_coefficient(
    elastic_modulus_1_mpa: float,
    poisson_ratio_1: float,
    elastic_modulus_2_mpa: float,
    poisson_ratio_2: float,
) -> float:
    """Calculate ZE from Eq. (10-8)/(10-9) material elasticity relation."""
    _positive("elastic_modulus_1_mpa", elastic_modulus_1_mpa)
    _positive("elastic_modulus_2_mpa", elastic_modulus_2_mpa)
    for name, value in (
        ("poisson_ratio_1", poisson_ratio_1),
        ("poisson_ratio_2", poisson_ratio_2),
    ):
        if not isfinite(value) or not 0 <= value < 0.5:
            raise ValueError(f"{name} must satisfy 0 <= value < 0.5")
    denominator = pi * (
        (1.0 - poisson_ratio_1**2) / elastic_modulus_1_mpa
        + (1.0 - poisson_ratio_2**2) / elastic_modulus_2_mpa
    )
    return sqrt(1.0 / denominator)


def calculate_spur_gear_contact_ratio_factor(
    transverse_contact_ratio: float,
) -> float:
    """Calculate Zε from Eq. (10-9); for εα<2, textbook sets Zε=1."""
    _positive("transverse_contact_ratio", transverse_contact_ratio)
    if transverse_contact_ratio < 2.0:
        return 1.0
    if transverse_contact_ratio > 4.0:
        raise ValueError("transverse_contact_ratio must not exceed 4 for Eq. (10-9)")
    return sqrt((4.0 - transverse_contact_ratio) / 3.0)


def calculate_spur_gear_bending_contact_ratio_factor(
    transverse_contact_ratio: float,
) -> float:
    """Calculate Yε=0.25+0.75/εα from Eq. (10-5)."""
    _positive("transverse_contact_ratio", transverse_contact_ratio)
    return 0.25 + 0.75 / transverse_contact_ratio


def calculate_spur_gear_bending_stress(
    torque_nmm: float,
    module_mm: float,
    pinion_tooth_count: int,
    face_width_mm: float,
    bending_load_factor_KF: float,
    tooth_form_factor_YFa: float,
    stress_correction_factor_YSa: float,
    bending_contact_ratio_factor_Yepsilon: float,
) -> float:
    """Calculate root bending stress using textbook Eq. (10-4)."""
    _positive("torque_nmm", torque_nmm)
    _positive("module_mm", module_mm)
    _positive("face_width_mm", face_width_mm)
    for name, value in (
        ("bending_load_factor_KF", bending_load_factor_KF),
        ("tooth_form_factor_YFa", tooth_form_factor_YFa),
        ("stress_correction_factor_YSa", stress_correction_factor_YSa),
        ("bending_contact_ratio_factor_Yepsilon", bending_contact_ratio_factor_Yepsilon),
    ):
        _positive(name, value)
    if not isinstance(pinion_tooth_count, int) or isinstance(pinion_tooth_count, bool) or pinion_tooth_count < 17:
        raise ValueError("pinion_tooth_count must be an integer >= 17")
    d1 = module_mm * pinion_tooth_count
    ft = 2.0 * torque_nmm / d1
    return (
        bending_load_factor_KF * ft * tooth_form_factor_YFa
        * stress_correction_factor_YSa * bending_contact_ratio_factor_Yepsilon
        / (face_width_mm * module_mm)
    )


def calculate_spur_gear_contact_stress(
    torque_nmm: float,
    pinion_pitch_diameter_mm: float,
    gear_ratio: float,
    face_width_mm: float,
    contact_load_factor_KH: float,
    zone_factor_ZH: float,
    elastic_coefficient_ZE: float,
    contact_ratio_factor_Zepsilon: float,
) -> float:
    """Calculate Hertz contact stress using textbook Eq. (10-10)."""
    _positive("torque_nmm", torque_nmm)
    _positive("pinion_pitch_diameter_mm", pinion_pitch_diameter_mm)
    _positive("gear_ratio", gear_ratio)
    _positive("face_width_mm", face_width_mm)
    for name, value in (
        ("contact_load_factor_KH", contact_load_factor_KH),
        ("zone_factor_ZH", zone_factor_ZH),
        ("elastic_coefficient_ZE", elastic_coefficient_ZE),
        ("contact_ratio_factor_Zepsilon", contact_ratio_factor_Zepsilon),
    ):
        _positive(name, value)
    phi_d = face_width_mm / pinion_pitch_diameter_mm
    sigma_h = sqrt(
        2.0 * contact_load_factor_KH * torque_nmm
        * (gear_ratio + 1.0) / (phi_d * pinion_pitch_diameter_mm**3 * gear_ratio)
    ) * zone_factor_ZH * elastic_coefficient_ZE * contact_ratio_factor_Zepsilon
    return sigma_h


def design_spur_gear_module_from_bending(
    torque_nmm: float,
    pinion_tooth_count: int,
    face_width_coefficient_phi_d: float,
    bending_load_factor_KF: float,
    tooth_form_factor_YFa: float,
    stress_correction_factor_YSa: float,
    bending_contact_ratio_factor_Yepsilon: float,
    allowable_bending_stress_mpa: float,
) -> float:
    """Minimum module from textbook Eq. (10-7), external spur gear."""
    _positive("torque_nmm", torque_nmm)
    _positive("face_width_coefficient_phi_d", face_width_coefficient_phi_d)
    _positive("bending_load_factor_KF", bending_load_factor_KF)
    _positive("tooth_form_factor_YFa", tooth_form_factor_YFa)
    _positive("stress_correction_factor_YSa", stress_correction_factor_YSa)
    _positive("bending_contact_ratio_factor_Yepsilon", bending_contact_ratio_factor_Yepsilon)
    _positive("allowable_bending_stress_mpa", allowable_bending_stress_mpa)
    if not isinstance(pinion_tooth_count, int) or isinstance(pinion_tooth_count, bool) or pinion_tooth_count < 17:
        raise ValueError("pinion_tooth_count must be an integer >= 17")
    inside = (
        2.0 * bending_load_factor_KF * torque_nmm
        * bending_contact_ratio_factor_Yepsilon
        / (face_width_coefficient_phi_d * pinion_tooth_count**2)
        * (tooth_form_factor_YFa * stress_correction_factor_YSa
           / allowable_bending_stress_mpa)
    )
    return inside ** (1.0 / 3.0)


def design_spur_gear_pitch_diameter_from_contact(
    torque_nmm: float,
    gear_ratio: float,
    face_width_coefficient_phi_d: float,
    contact_load_factor_KH: float,
    zone_factor_ZH: float,
    elastic_coefficient_ZE: float,
    contact_ratio_factor_Zepsilon: float,
    allowable_contact_stress_mpa: float,
) -> float:
    """Minimum pinion pitch diameter from textbook Eq. (10-11)."""
    _positive("torque_nmm", torque_nmm)
    _positive("gear_ratio", gear_ratio)
    _positive("face_width_coefficient_phi_d", face_width_coefficient_phi_d)
    _positive("contact_load_factor_KH", contact_load_factor_KH)
    _positive("zone_factor_ZH", zone_factor_ZH)
    _positive("elastic_coefficient_ZE", elastic_coefficient_ZE)
    _positive("contact_ratio_factor_Zepsilon", contact_ratio_factor_Zepsilon)
    _positive("allowable_contact_stress_mpa", allowable_contact_stress_mpa)
    inside = (
        2.0 * contact_load_factor_KH * torque_nmm
        * (gear_ratio + 1.0)
        / (face_width_coefficient_phi_d * gear_ratio)
        * (zone_factor_ZH * elastic_coefficient_ZE * contact_ratio_factor_Zepsilon
           / allowable_contact_stress_mpa) ** 2
    )
    return inside ** (1.0 / 3.0)


def evaluate_spur_gear_strength(
    stress_mpa: float,
    allowable_stress_mpa: float,
    *,
    stress_mode: str,
    formula_id: str,
    printed_page: int,
    pdf_page: int,
) -> SpurGearStrengthResult:
    """Compare a computed stress with its matching allowable stress."""
    _positive("stress_mpa", stress_mpa)
    _positive("allowable_stress_mpa", allowable_stress_mpa)
    if stress_mode not in ("bending", "contact"):
        raise ValueError("stress_mode must be 'bending' or 'contact'")
    return SpurGearStrengthResult(
        stress_mpa, allowable_stress_mpa,
        allowable_stress_mpa / stress_mpa,
        stress_mpa <= allowable_stress_mpa,
        "BK-MD11-1to4", formula_id,
        printed_page, pdf_page
    )



@dataclass(frozen=True)
class SpurGearContactRatio:
    """Geometry-derived transverse contact ratio for an external spur-gear pair."""

    transverse_contact_ratio: float
    working_pressure_angle_deg: float
    path_of_contact_mm: float
    base_pitch_mm: float
    source_id: str = "BK-MD11-1to4"
    formula_id: str = "渐开线外啮合直齿轮端面重合度几何关系"
    verification_status: str = "formula page cross-check pending"


def calculate_spur_gear_transverse_contact_ratio(
    module_mm: float,
    pinion_tooth_count: int,
    gear_tooth_count: int,
    pressure_angle_deg: float = 20.0,
    *,
    addendum_coefficient: float = 1.0,
    pinion_profile_shift_coefficient: float = 0.0,
    gear_profile_shift_coefficient: float = 0.0,
    working_center_distance_mm: float | None = None,
) -> SpurGearContactRatio:
    """Calculate epsilon_alpha from involute geometry for external spur gears.

    The path of contact is:
      sqrt(ra1²-rb1²) + sqrt(ra2²-rb2²) - aw*sin(alpha_w)
    and epsilon_alpha is path_of_contact / (pi*m*cos(alpha)).

    Addendum radii include the supplied profile-shift coefficients. If no
    working center distance is supplied, the reference center distance is used.
    The equation is a geometry relation; its exact printed-page citation is
    intentionally marked pending until the source scan is page-checked.
    """
    _positive("module_mm", module_mm)
    _positive("addendum_coefficient", addendum_coefficient)
    for name, value in (
        ("pinion_profile_shift_coefficient", pinion_profile_shift_coefficient),
        ("gear_profile_shift_coefficient", gear_profile_shift_coefficient),
    ):
        if not isfinite(value):
            raise ValueError(f"{name} must be finite")
    for name, value in (
        ("pinion_tooth_count", pinion_tooth_count),
        ("gear_tooth_count", gear_tooth_count),
    ):
        if not isinstance(value, int) or isinstance(value, bool) or value < 1:
            raise ValueError(f"{name} must be a positive integer")
    if not isfinite(pressure_angle_deg) or not 0.0 < pressure_angle_deg < 45.0:
        raise ValueError("pressure_angle_deg must be between 0 and 45 degrees")

    alpha = radians(pressure_angle_deg)
    reference_center_distance = (
        module_mm * (pinion_tooth_count + gear_tooth_count) / 2.0
    )
    aw = (
        reference_center_distance
        if working_center_distance_mm is None
        else working_center_distance_mm
    )
    _positive("working_center_distance_mm", aw)

    cos_alpha_w = reference_center_distance * cos(alpha) / aw
    if cos_alpha_w > 1.0 + 1e-12:
        raise ValueError(
            "working center distance is too small for a real involute working pressure angle"
        )
    alpha_w = acos(min(1.0, cos_alpha_w))

    r1 = module_mm * pinion_tooth_count / 2.0
    r2 = module_mm * gear_tooth_count / 2.0
    rb1, rb2 = r1 * cos(alpha), r2 * cos(alpha)
    ra1 = module_mm * (
        pinion_tooth_count / 2.0 + addendum_coefficient
        + pinion_profile_shift_coefficient
    )
    ra2 = module_mm * (
        gear_tooth_count / 2.0 + addendum_coefficient
        + gear_profile_shift_coefficient
    )
    if ra1 <= rb1 or ra2 <= rb2:
        raise ValueError("both addendum radii must exceed their base-circle radii")

    path = (
        sqrt(ra1**2 - rb1**2)
        + sqrt(ra2**2 - rb2**2)
        - aw * sin(alpha_w)
    )
    base_pitch = pi * module_mm * cos(alpha)
    if path <= 0.0:
        raise ValueError("gear geometry produces a non-positive path of contact")
    ratio = path / base_pitch
    return SpurGearContactRatio(
        ratio, alpha_w * 180.0 / pi, path, base_pitch
    )



@dataclass(frozen=True)
class SpurGearTransverseLoadDistributionFactor:
    hardness_class: str
    gear_type: str
    precision_grade: int
    ka_ft_over_b_n_per_mm: float
    KHalpha: float
    KFalpha: float
    is_lower_bound: bool
    source_id: str
    table_id: str
    printed_page: int
    pdf_page: int
    notes: str


def select_spur_gear_transverse_load_distribution_factor(
    hardness_class: str,
    precision_grade: int,
    ka_ft_over_b_n_per_mm: float,
    *,
    gear_type: str = "spur",
) -> SpurGearTransverseLoadDistributionFactor:
    """Select Table 10-3 KHα/KFα for cylindrical spur or helical gears.

    The low-load column (<100 N/mm) is printed as a lower bound and applies
    to accuracy grade 5 or lower precision (grade number >= 5). It is not an
    exact final selection. KA*Ft/b must include the application factor KA.
    """
    if hardness_class not in ("hard", "soft"):
        raise ValueError("hardness_class must be 'hard' or 'soft'")
    if gear_type not in ("spur", "helical"):
        raise ValueError("gear_type must be 'spur' or 'helical'")
    if (
        not isinstance(precision_grade, int)
        or isinstance(precision_grade, bool)
        or precision_grade < 1
    ):
        raise ValueError("precision_grade must be a positive integer")
    _positive("ka_ft_over_b_n_per_mm", ka_ft_over_b_n_per_mm)

    lower_bound = ka_ft_over_b_n_per_mm < 100.0
    if lower_bound:
        if precision_grade < 5:
            raise ValueError(
                "Table 10-3 low-load column applies only to accuracy grade 5 or lower precision"
            )
        value = 1.2 if gear_type == "spur" else 1.4
        note = (
            f"Table 10-3 prints KHα/KFα >= {value:.1f} for "
            f"{hardness_class}-tooth-face {gear_type} gears when KA*Ft/b < 100 N/mm; "
            f"{value:.1f} is only a lower bound, not a final exact selection."
        )
    else:
        if gear_type == "spur" and hardness_class == "hard":
            values = {5: 1.0, 6: 1.0, 7: 1.1, 8: 1.2}
        elif gear_type == "spur" and hardness_class == "soft":
            values = {5: 1.0, 6: 1.0, 7: 1.0, 8: 1.1}
        elif gear_type == "helical" and hardness_class == "hard":
            values = {5: 1.0, 6: 1.1, 7: 1.2, 8: 1.4}
        else:
            values = {5: 1.0, 6: 1.1, 7: 1.2, 8: 1.4}
        if precision_grade not in values:
            raise ValueError(
                f"unsupported {hardness_class}-tooth-face {gear_type} precision grade in Table 10-3"
            )
        value = values[precision_grade]
        note = (
            f"Exact Table 10-3 row: {hardness_class}-tooth-face {gear_type}, "
            f"accuracy grade {precision_grade}, KA*Ft/b >= 100 N/mm."
        )

    return SpurGearTransverseLoadDistributionFactor(
        hardness_class=hardness_class,
        gear_type=gear_type,
        precision_grade=precision_grade,
        ka_ft_over_b_n_per_mm=ka_ft_over_b_n_per_mm,
        KHalpha=value,
        KFalpha=value,
        is_lower_bound=lower_bound,
        source_id="BK-MD11-1to4",
        table_id="表10-3",
        printed_page=207,
        pdf_page=210,
        notes=note,
    )


@dataclass(frozen=True)
class StraightBevelGearTransverseLoadDistributionFactor:
    KHalpha: float
    KFalpha: float
    source_id: str
    rule_id: str
    printed_page: int
    pdf_page: int
    notes: str


def select_straight_bevel_gear_transverse_load_distribution_factor(
) -> StraightBevelGearTransverseLoadDistributionFactor:
    """Apply the textbook's simplified K-alpha rule specifically to straight bevel gears."""
    return StraightBevelGearTransverseLoadDistributionFactor(
        KHalpha=1.0,
        KFalpha=1.0,
        source_id="BK-MD11-1to4",
        rule_id="表10-3前简化方法文字规则",
        printed_page=207,
        pdf_page=210,
        notes="The text explicitly states KHα=KFα=1 for straight bevel gear transmission; this is not a rule for straight cylindrical spur gears.",
    )


@dataclass(frozen=True)
class SpurGearGeometryFactors:
    """Bending/contact factors derived from one consistent spur-gear geometry."""

    geometry: SpurGearContactRatio
    bending_contact_ratio_factor_Yepsilon: float
    contact_ratio_factor_Zepsilon: float
    source_id: str = "BK-MD11-1to4"
    bending_formula_id: str = "式(10-5)"
    contact_formula_id: str = "式(10-9)"
    verification_status: str = "equations image-checked; geometry equation page cross-check pending"


def calculate_spur_gear_geometry_factors(
    module_mm: float,
    pinion_tooth_count: int,
    gear_tooth_count: int,
    pressure_angle_deg: float = 20.0,
    *,
    addendum_coefficient: float = 1.0,
    pinion_profile_shift_coefficient: float = 0.0,
    gear_profile_shift_coefficient: float = 0.0,
    working_center_distance_mm: float | None = None,
) -> SpurGearGeometryFactors:
    """Calculate εα once, then derive the textbook Yε and Zε factors.

    This convenience function connects geometry-derived transverse contact
    ratio directly to the bending and contact strength equations. It does not
    infer allowable stresses or load factors.
    """
    geometry = calculate_spur_gear_transverse_contact_ratio(
        module_mm,
        pinion_tooth_count,
        gear_tooth_count,
        pressure_angle_deg,
        addendum_coefficient=addendum_coefficient,
        pinion_profile_shift_coefficient=pinion_profile_shift_coefficient,
        gear_profile_shift_coefficient=gear_profile_shift_coefficient,
        working_center_distance_mm=working_center_distance_mm,
    )
    epsilon = geometry.transverse_contact_ratio
    return SpurGearGeometryFactors(
        geometry=geometry,
        bending_contact_ratio_factor_Yepsilon=(
            calculate_spur_gear_bending_contact_ratio_factor(epsilon)
        ),
        contact_ratio_factor_Zepsilon=(
            calculate_spur_gear_contact_ratio_factor(epsilon)
        ),
    )


@dataclass(frozen=True)
class SpurGearPairStressResult:
    """Geometry-connected bending/contact stress results; allowable stresses remain external."""

    geometry_factors: SpurGearGeometryFactors
    tooth_form_factors: SpurGearToothFormFactors
    pinion_pitch_diameter_mm: float
    gear_ratio: float
    bending_load_factor_KF: float
    contact_load_factor_KH: float
    zone_factor_ZH: float
    elastic_coefficient_ZE_mpa_sqrt: float
    bending_stress_mpa: float
    contact_stress_mpa: float
    source_id: str = "BK-MD11-1to4"
    bending_formula_id: str = "式(10-4)"
    bending_printed_page: int = 212
    bending_pdf_page: int = 215
    contact_formula_id: str = "式(10-10)"
    contact_printed_page: int = 214
    contact_pdf_page: int = 217
    verification_status: str = "calculation chain connected; KV/KHβ/KFβ and allowable stresses are explicit inputs"


def calculate_spur_gear_pair_stresses_from_geometry(
    torque_nmm: float,
    module_mm: float,
    pinion_tooth_count: int,
    gear_tooth_count: int,
    face_width_mm: float,
    bending_load_factor_KF: float,
    contact_load_factor_KH: float,
    elastic_coefficient_ZE_mpa_sqrt: float,
    *,
    pressure_angle_deg: float = 20.0,
    addendum_coefficient: float = 1.0,
    pinion_profile_shift_coefficient: float = 0.0,
    gear_profile_shift_coefficient: float = 0.0,
    working_center_distance_mm: float | None = None,
) -> SpurGearPairStressResult:
    """Calculate both spur-gear stresses using one geometry-derived εα.

    KV, KHβ/KFβ and allowable fatigue stresses are deliberately not inferred.
    Pass complete KH/KF products and a material-pair ZE from verified inputs.
    """
    _positive("torque_nmm", torque_nmm)
    _positive("module_mm", module_mm)
    _positive("face_width_mm", face_width_mm)
    _positive("bending_load_factor_KF", bending_load_factor_KF)
    _positive("contact_load_factor_KH", contact_load_factor_KH)
    _positive("elastic_coefficient_ZE_mpa_sqrt", elastic_coefficient_ZE_mpa_sqrt)
    for name, value in (
        ("pinion_tooth_count", pinion_tooth_count),
        ("gear_tooth_count", gear_tooth_count),
    ):
        if not isinstance(value, int) or isinstance(value, bool) or value < 17:
            raise ValueError(f"{name} must be an integer >= 17 for this Table 10-5 external-gear workflow")

    if not isfinite(pressure_angle_deg) or abs(pressure_angle_deg - 20.0) > 1e-9:
        raise ValueError("Table 10-5 tooth-form factors are currently verified only for 20-degree standard spur gears")
    if abs(pinion_profile_shift_coefficient) > 1e-12 or abs(gear_profile_shift_coefficient) > 1e-12:
        raise ValueError("profile-shifted tooth-form factors are not yet source-verified; use standard unshifted gears")
    if gear_tooth_count <= pinion_tooth_count:
        raise ValueError("gear_tooth_count must exceed pinion_tooth_count for this pinion-driven reducer workflow")

    geometry_factors = calculate_spur_gear_geometry_factors(
        module_mm,
        pinion_tooth_count,
        gear_tooth_count,
        pressure_angle_deg,
        addendum_coefficient=addendum_coefficient,
        pinion_profile_shift_coefficient=pinion_profile_shift_coefficient,
        gear_profile_shift_coefficient=gear_profile_shift_coefficient,
        working_center_distance_mm=working_center_distance_mm,
    )
    tooth_factors = select_spur_gear_tooth_form_factors(pinion_tooth_count)
    pitch_diameter = module_mm * pinion_tooth_count
    ratio = gear_tooth_count / pinion_tooth_count
    zone_factor = calculate_spur_gear_zone_factor(pressure_angle_deg)
    bending_stress = calculate_spur_gear_bending_stress(
        torque_nmm,
        module_mm,
        pinion_tooth_count,
        face_width_mm,
        bending_load_factor_KF,
        tooth_factors.tooth_form_factor_YFa,
        tooth_factors.stress_correction_factor_YSa,
        geometry_factors.bending_contact_ratio_factor_Yepsilon,
    )
    contact_stress = calculate_spur_gear_contact_stress(
        torque_nmm,
        pitch_diameter,
        ratio,
        face_width_mm,
        contact_load_factor_KH,
        zone_factor,
        elastic_coefficient_ZE_mpa_sqrt,
        geometry_factors.contact_ratio_factor_Zepsilon,
    )
    return SpurGearPairStressResult(
        geometry_factors=geometry_factors,
        tooth_form_factors=tooth_factors,
        pinion_pitch_diameter_mm=pitch_diameter,
        gear_ratio=ratio,
        bending_load_factor_KF=bending_load_factor_KF,
        contact_load_factor_KH=contact_load_factor_KH,
        zone_factor_ZH=zone_factor,
        elastic_coefficient_ZE_mpa_sqrt=elastic_coefficient_ZE_mpa_sqrt,
        bending_stress_mpa=bending_stress,
        contact_stress_mpa=contact_stress,
    )

@dataclass(frozen=True)
class SpurGearAllowableFatigueStress:
    """Allowable gear fatigue stress from explicit chart fatigue limit and life factor."""

    allowable_stress_mpa: float
    fatigue_limit_mpa: float
    life_factor_KN: float
    safety_factor: float
    stress_mode: str
    source_id: str = "BK-MD11-1to4"
    formula_id: str = "式(10-14)"
    printed_page: int = 218
    pdf_page: int = 221
    notes: str = "Fatigue limit and life factor are explicit inputs; no material/chart value is inferred."


def calculate_spur_gear_stress_cycles(
    gear_speed_rpm: float,
    engagements_per_revolution: float,
    operating_life_hours: float,
) -> float:
    """Calculate tooth stress cycles N=60*n*j*Lh, textbook Eq. (10-15).

    n is gear speed in r/min, j is the number of engagements of the same
    tooth flank per revolution, and Lh is operating life in hours.
    """
    _positive("gear_speed_rpm", gear_speed_rpm)
    _positive("engagements_per_revolution", engagements_per_revolution)
    _positive("operating_life_hours", operating_life_hours)
    return 60.0 * gear_speed_rpm * engagements_per_revolution * operating_life_hours


@dataclass(frozen=True)
class SpurGearPostNcReviewRecord:
    """Explicit human-review record for the empirical hatched region N > Nc."""

    datum: SpurGearFatigueChartDatum
    cycles_N: float
    cycles_Nc: float
    material_group: int
    engineering_rationale: str


def build_spur_gear_post_nc_review_record(
    life_factor_KN: float,
    cycles_N: float,
    cycles_Nc: float,
    *,
    figure_id: str,
    material_group: int,
    material_key: str,
    hardness_value: float,
    hardness_scale: str,
    quality_grade: str,
    material_condition_key: str,
    curve_id: str,
    engineering_rationale: str,
) -> SpurGearPostNcReviewRecord:
    """Record a caller-selected KN in the textbook's empirical N > Nc zone.

    The textbook labels this hatched region as an experience-based selection
    area, not a unique numerical curve. This function therefore requires an
    explicit KN and rationale, and deliberately returns a non-approved
    datum. It cannot pass the Eq. (10-14) design-release gate until a separate
    engineering review supplies an approval reference and promotes the datum.
    """
    _positive("life_factor_KN", life_factor_KN)
    _positive("cycles_N", cycles_N)
    _positive("cycles_Nc", cycles_Nc)
    _positive("hardness_value", hardness_value)
    if cycles_N <= cycles_Nc:
        raise ValueError("post-Nc empirical selection requires cycles_N > cycles_Nc")
    if figure_id not in ("图10-18", "图10-19"):
        raise ValueError("figure_id must be 图10-18 or 图10-19")
    if (
        not isinstance(material_group, int)
        or isinstance(material_group, bool)
        or material_group not in (1, 2, 3, 4)
    ):
        raise ValueError("material_group must be 1, 2, 3 or 4")
    if not material_key.strip():
        raise ValueError("material_key is required")
    if not material_condition_key.strip():
        raise ValueError("material_condition_key is required")
    if not curve_id.strip():
        raise ValueError("curve_id is required")
    if hardness_scale not in ("HBW", "HRC", "HV"):
        raise ValueError("hardness_scale must be HBW, HRC or HV")
    if quality_grade not in ("ME", "MQ", "ML", "ML=MQ"):
        raise ValueError("quality_grade must be ME, MQ, ML or ML=MQ")
    if not engineering_rationale.strip():
        raise ValueError("engineering_rationale is required for empirical N > Nc selection")
    printed_page, pdf_page = (
        (218, 221) if figure_id == "图10-18" else (219, 222)
    )
    datum = SpurGearFatigueChartDatum(
        value=life_factor_KN,
        figure_id=figure_id,
        material_key=material_key,
        hardness_value=hardness_value,
        hardness_scale=hardness_scale,
        quality_grade=quality_grade,
        source_id="BK-MD11-1to4",
        printed_page=printed_page,
        pdf_page=pdf_page,
        verification_status="manual_review_required_post_Nc",
        approval_reference="",
        is_extrapolated=False,
        material_condition_key=material_condition_key,
        curve_id=curve_id,
        chart_abscissa_value=cycles_N,
        chart_abscissa_quantity="N_cycles",
    )
    return SpurGearPostNcReviewRecord(
        datum=datum,
        cycles_N=cycles_N,
        cycles_Nc=cycles_Nc,
        material_group=material_group,
        engineering_rationale=engineering_rationale,
    )


@dataclass(frozen=True)
class SpurGearQualityMidpointReviewRecord:
    """Human-review record for the textbook's usual MQ/ML midpoint practice."""

    mq_datum: SpurGearFatigueChartDatum
    ml_datum: SpurGearFatigueChartDatum
    midpoint_datum: SpurGearFatigueChartDatum
    engineering_rationale: str


def build_spur_gear_mq_ml_midpoint_review_record(
    mq_datum: SpurGearFatigueChartDatum,
    ml_datum: SpurGearFatigueChartDatum,
    *,
    engineering_rationale: str,
) -> SpurGearQualityMidpointReviewRecord:
    """Build a non-approved midpoint datum from matching approved MQ and ML data.

    The textbook says that values are generally taken between MQ and ML. This
    helper makes that choice explicit and auditable; it does not silently
    choose the midpoint for a design. Both source data must already be
    approved, match in figure/material/hardness/source/page, and be
    non-extrapolated. The returned midpoint remains blocked until a separate
    engineering review approves it.
    """
    if not isinstance(mq_datum, SpurGearFatigueChartDatum):
        raise TypeError("mq_datum must be SpurGearFatigueChartDatum")
    if not isinstance(ml_datum, SpurGearFatigueChartDatum):
        raise TypeError("ml_datum must be SpurGearFatigueChartDatum")
    _positive("MQ chart datum value", mq_datum.value)
    _positive("ML chart datum value", ml_datum.value)
    _positive("MQ chart datum hardness_value", mq_datum.hardness_value)
    _positive("ML chart datum hardness_value", ml_datum.hardness_value)
    if mq_datum.quality_grade != "MQ" or ml_datum.quality_grade != "ML":
        raise ValueError("midpoint requires one MQ datum and one ML datum")
    if mq_datum.figure_id not in ("图10-20", "图10-21") or ml_datum.figure_id not in ("图10-20", "图10-21"):
        raise ValueError("MQ/ML midpoint applies only to fatigue-limit figures 图10-20 or 图10-21")
    if mq_datum.verification_status != "approved_design_release":
        raise ValueError("MQ datum must be approved for design release")
    if ml_datum.verification_status != "approved_design_release":
        raise ValueError("ML datum must be approved for design release")
    if not mq_datum.approval_reference.strip() or not ml_datum.approval_reference.strip():
        raise ValueError("MQ and ML approval references are required")
    for label, datum in (("MQ", mq_datum), ("ML", ml_datum)):
        if not datum.material_condition_key.strip():
            raise ValueError(f"{label} material_condition_key is required")
        if not datum.curve_id.strip():
            raise ValueError(f"{label} curve_id is required")
        if datum.chart_abscissa_value is None or not isfinite(datum.chart_abscissa_value) or datum.chart_abscissa_value <= 0:
            raise ValueError(f"{label} chart_abscissa_value must be finite and > 0")
        if not datum.chart_abscissa_quantity.strip():
            raise ValueError(f"{label} chart_abscissa_quantity is required")
        if datum.chart_abscissa_quantity != datum.hardness_scale:
            raise ValueError(f"{label} chart_abscissa_quantity must match hardness_scale")
        if abs(datum.chart_abscissa_value - datum.hardness_value) > 1e-9:
            raise ValueError(f"{label} chart_abscissa_value must match hardness_value")
    matching_fields = (
        "figure_id", "material_key", "hardness_value", "hardness_scale",
        "source_id", "printed_page", "pdf_page", "material_condition_key",
        "chart_abscissa_value", "chart_abscissa_quantity",
    )
    for field_name in matching_fields:
        if getattr(mq_datum, field_name) != getattr(ml_datum, field_name):
            raise ValueError(f"MQ and ML {field_name} values must match")
    if mq_datum.is_extrapolated or ml_datum.is_extrapolated:
        raise ValueError("MQ/ML midpoint does not accept extrapolated source data")
    if not engineering_rationale.strip():
        raise ValueError("engineering_rationale is required for MQ/ML midpoint review")
    uncertainties = (mq_datum.value_uncertainty, ml_datum.value_uncertainty)
    if not all(isfinite(value) and value >= 0 for value in uncertainties):
        raise ValueError("MQ and ML value_uncertainty values must be finite and >= 0")
    midpoint = SpurGearFatigueChartDatum(
        value=(mq_datum.value + ml_datum.value) / 2.0,
        figure_id=mq_datum.figure_id,
        material_key=mq_datum.material_key,
        hardness_value=mq_datum.hardness_value,
        hardness_scale=mq_datum.hardness_scale,
        quality_grade="MQ_ML_MIDPOINT",
        source_id=mq_datum.source_id,
        printed_page=mq_datum.printed_page,
        pdf_page=mq_datum.pdf_page,
        verification_status="manual_review_required_quality_midpoint",
        approval_reference="",
        is_extrapolated=False,
        value_uncertainty=(mq_datum.value_uncertainty + ml_datum.value_uncertainty) / 2.0,
        chart_abscissa_value=mq_datum.chart_abscissa_value,
        chart_abscissa_quantity=mq_datum.chart_abscissa_quantity,
        material_condition_key=mq_datum.material_condition_key,
        curve_id="derived_MQ_ML_midpoint",
    )
    return SpurGearQualityMidpointReviewRecord(
        mq_datum=mq_datum,
        ml_datum=ml_datum,
        midpoint_datum=midpoint,
        engineering_rationale=engineering_rationale,
    )


def calculate_spur_gear_allowable_fatigue_stress(
    fatigue_limit_mpa: float,
    life_factor_KN: float,
    safety_factor: float,
    *,
    stress_mode: str,
) -> SpurGearAllowableFatigueStress:
    """Calculate [σ]=KN*σlim/S from textbook Eq. (10-14).

    KN and σlim must be selected from the applicable original textbook
    figures/material conditions by the caller. For straight spur gears,
    the textbook requires SF >= 1.5 for tooth-root bending; contact fatigue
    may use SH=1.0. The function deliberately does not infer either input.
    """
    _positive("fatigue_limit_mpa", fatigue_limit_mpa)
    _positive("life_factor_KN", life_factor_KN)
    _positive("safety_factor", safety_factor)
    if stress_mode not in ("bending", "contact"):
        raise ValueError("stress_mode must be 'bending' or 'contact'")
    if stress_mode == "bending" and safety_factor < 1.5:
        raise ValueError("straight spur-gear bending safety factor must be >= 1.5 per textbook")
    if stress_mode == "contact" and safety_factor < 1.0:
        raise ValueError("contact fatigue safety factor must be >= 1.0 per textbook")
    return SpurGearAllowableFatigueStress(
        allowable_stress_mpa=life_factor_KN * fatigue_limit_mpa / safety_factor,
        fatigue_limit_mpa=fatigue_limit_mpa,
        life_factor_KN=life_factor_KN,
        safety_factor=safety_factor,
        stress_mode=stress_mode,
    )



def calculate_spur_gear_allowable_fatigue_stress_from_chart_data(
    fatigue_limit_datum: SpurGearFatigueChartDatum,
    life_factor_datum: SpurGearFatigueChartDatum,
    safety_factor: float,
    *,
    stress_mode: str,
    quality_grade: str,
    allow_extrapolation: bool = False,
) -> SpurGearFatigueChartSelection:
    """Apply Eq. (10-14) only to approved, provenance-complete chart data.

    Bending requires σ_Flim from Fig.10-20 and K_FN from Fig.10-18.
    Contact requires σ_Hlim from Fig.10-21 and K_HN from Fig.10-19.
    This gate does not replace engineering review of material suitability.
    """
    if quality_grade not in ("ME", "MQ", "ML", "MQ_ML_MIDPOINT"):
        raise ValueError("requested quality_grade must be ME, MQ, ML or MQ_ML_MIDPOINT")
    if stress_mode == "bending":
        expected_limit_figure, expected_life_figure = "图10-20", "图10-18"
    elif stress_mode == "contact":
        expected_limit_figure, expected_life_figure = "图10-21", "图10-19"
    else:
        raise ValueError("stress_mode must be 'bending' or 'contact'")

    def validate(datum: SpurGearFatigueChartDatum, expected_figure: str) -> None:
        _positive("chart datum value", datum.value)
        _positive("chart datum hardness_value", datum.hardness_value)
        if datum.figure_id != expected_figure:
            raise ValueError(f"{expected_figure} is required for {stress_mode} chart selection")
        if datum.verification_status != "approved_design_release":
            raise ValueError("chart datum is not approved for design release")
        if not datum.approval_reference.strip():
            raise ValueError("chart datum approval_reference is required")
        if not datum.source_id.strip() or not datum.material_key.strip():
            raise ValueError("chart datum source_id and material_key are required")
        if not datum.material_condition_key.strip():
            raise ValueError("chart datum material_condition_key is required")
        if not datum.curve_id.strip():
            raise ValueError("chart datum curve_id is required")
        if datum.chart_abscissa_value is None:
            raise ValueError("chart datum chart_abscissa_value is required")
        _positive("chart datum chart_abscissa_value", datum.chart_abscissa_value)
        if not datum.chart_abscissa_quantity.strip():
            raise ValueError("chart datum chart_abscissa_quantity is required")
        if expected_figure in ("图10-20", "图10-21"):
            if datum.chart_abscissa_quantity != datum.hardness_scale:
                raise ValueError("fatigue-limit chart abscissa quantity must match hardness_scale")
            if abs(datum.chart_abscissa_value - datum.hardness_value) > 1e-9:
                raise ValueError("fatigue-limit chart abscissa value must match hardness_value")
        elif datum.chart_abscissa_quantity != "N_cycles":
            raise ValueError("fatigue-life chart abscissa quantity must be N_cycles")
        if datum.hardness_scale not in ("HBW", "HRC", "HV"):
            raise ValueError("hardness_scale must be HBW, HRC or HV")
        if datum.quality_grade not in ("ME", "MQ", "ML", "ML=MQ", "MQ_ML_MIDPOINT"):
            raise ValueError("chart datum quality_grade must be ME, MQ, ML, ML=MQ or MQ_ML_MIDPOINT")
        if datum.quality_grade != quality_grade and not (
            datum.quality_grade == "ML=MQ" and quality_grade in ("ML", "MQ")
        ):
            raise ValueError("chart datum quality grade does not cover requested quality_grade")
        if datum.printed_page <= 0 or datum.pdf_page <= 0:
            raise ValueError("chart datum printed_page and pdf_page must be positive")
        if datum.is_extrapolated and not allow_extrapolation:
            raise ValueError("extrapolated chart datum requires explicit allow_extrapolation=True")

    validate(fatigue_limit_datum, expected_limit_figure)
    validate(life_factor_datum, expected_life_figure)
    if fatigue_limit_datum.material_key != life_factor_datum.material_key:
        raise ValueError("fatigue-limit and life-factor material_key values must match")
    if fatigue_limit_datum.material_condition_key != life_factor_datum.material_condition_key:
        raise ValueError("fatigue-limit and life-factor material_condition_key values must match")
    if fatigue_limit_datum.hardness_scale != life_factor_datum.hardness_scale:
        raise ValueError("fatigue-limit and life-factor hardness scales must match")
    if abs(fatigue_limit_datum.hardness_value - life_factor_datum.hardness_value) > 1e-9:
        raise ValueError("fatigue-limit and life-factor hardness values must match")
    for datum in (fatigue_limit_datum, life_factor_datum):
        if datum.quality_grade != quality_grade and not (
            datum.quality_grade == "ML=MQ" and quality_grade in ("ML", "MQ")
        ):
            raise ValueError("fatigue chart quality grade does not cover requested quality_grade")

    result = calculate_spur_gear_allowable_fatigue_stress(
        fatigue_limit_datum.value,
        life_factor_datum.value,
        safety_factor,
        stress_mode=stress_mode,
    )
    return SpurGearFatigueChartSelection(
        allowable_stress=result,
        fatigue_limit_datum=fatigue_limit_datum,
        life_factor_datum=life_factor_datum,
    )


def calculate_spur_gear_allowable_fatigue_stress(
    fatigue_limit_mpa: float,
    life_factor_KN: float,
    safety_factor: float,
    *,
    stress_mode: str,
) -> SpurGearAllowableFatigueStress:
    """Calculate [σ]=KN*σlim/S from textbook Eq. (10-14).

    KN and σlim must be selected from the applicable original textbook
    figures/material conditions by the caller. For straight spur gears,
    the textbook requires SF >= 1.5 for tooth-root bending; contact fatigue
    may use SH=1.0. The function deliberately does not infer either input.
    """
    _positive("fatigue_limit_mpa", fatigue_limit_mpa)
    _positive("life_factor_KN", life_factor_KN)
    _positive("safety_factor", safety_factor)
    if stress_mode not in ("bending", "contact"):
        raise ValueError("stress_mode must be 'bending' or 'contact'")
    if stress_mode == "bending" and safety_factor < 1.5:
        raise ValueError("straight spur-gear bending safety factor must be >= 1.5 per textbook")
    if stress_mode == "contact" and safety_factor < 1.0:
        raise ValueError("contact fatigue safety factor must be >= 1.0 per textbook")
    return SpurGearAllowableFatigueStress(
        allowable_stress_mpa=life_factor_KN * fatigue_limit_mpa / safety_factor,
        fatigue_limit_mpa=fatigue_limit_mpa,
        life_factor_KN=life_factor_KN,
        safety_factor=safety_factor,
        stress_mode=stress_mode,
    )

