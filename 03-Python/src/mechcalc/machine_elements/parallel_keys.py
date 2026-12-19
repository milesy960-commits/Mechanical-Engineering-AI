"""Parallel-key sizing and strength checks from Chapter 6.

Source: 《机械设计》第十一版, printed pages 114–116 (PDF physical pages 118–120).
Torque input is N·m; dimensions are mm; stresses are MPa.
"""
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class ParallelKeySize:
    shaft_diameter_min_mm: float
    shaft_diameter_max_mm: float
    width_b_mm: float
    height_h_mm: float
    key_length_min_mm: float
    key_length_max_mm: float
    standard: str
    source_id: str
    table_id: str
    printed_page: int
    pdf_page: int


@dataclass(frozen=True)
class KeyAllowablePressureRange:
    weakest_material_class: str
    load_condition: str
    minimum_mpa: float
    maximum_mpa: float
    source_id: str
    table_id: str
    printed_page: int
    pdf_page: int


@dataclass(frozen=True)
class ParallelKeyStrengthCheck:
    key_type: str
    nominal_length_mm: float
    working_length_mm: float
    torque_nm: float
    shaft_diameter_mm: float
    width_b_mm: float
    height_h_mm: float
    contact_height_k_mm: float
    compressive_stress_mpa: float
    allowable_compressive_stress_mpa: float
    compressive_passes: bool
    shear_stress_mpa: float
    allowable_shear_stress_mpa: float | None
    shear_check_performed: bool
    shear_passes: bool | None
    passes: bool


_KEY_SIZE_ROWS = (
    (6, 8, 2, 2, 6, 20),
    (8, 10, 3, 3, 6, 36),
    (10, 12, 4, 4, 8, 45),
    (12, 17, 5, 5, 10, 56),
    (17, 22, 6, 6, 14, 70),
    (22, 30, 8, 7, 18, 90),
    (30, 38, 10, 8, 22, 110),
    (38, 44, 12, 8, 28, 140),
    (44, 50, 14, 9, 36, 160),
    (50, 58, 16, 10, 45, 180),
    (58, 65, 18, 11, 50, 200),
    (65, 75, 20, 12, 56, 220),
    (75, 85, 22, 14, 63, 250),
    (85, 95, 25, 14, 70, 280),
    (95, 110, 28, 16, 80, 320),
    (110, 130, 32, 18, 90, 360),
)
_STANDARD_LENGTHS = (
    6, 8, 10, 12, 14, 16, 18, 20, 22, 25, 28, 32, 36, 40, 45, 50,
    56, 63, 70, 80, 90, 100, 110, 125, 140, 160, 180, 200, 220,
    250, 280, 320, 360, 400,
)
_ALLOWABLE_PRESSURE = {
    ("steel", "static"): (120.0, 150.0),
    ("steel", "light_impact"): (100.0, 120.0),
    ("steel", "impact"): (60.0, 90.0),
    ("cast_iron", "static"): (70.0, 80.0),
    ("cast_iron", "light_impact"): (50.0, 60.0),
    ("cast_iron", "impact"): (30.0, 45.0),
}


def select_parallel_key_size(shaft_diameter_mm: float) -> ParallelKeySize:
    """Select standard A/B/C parallel-key cross-section from Table 6-1."""
    if not isfinite(shaft_diameter_mm) or shaft_diameter_mm < 6 or shaft_diameter_mm > 130:
        raise ValueError("shaft_diameter_mm must be within Table 6-1 range 6–130 mm")
    for d_min, d_max, b, h, l_min, l_max in _KEY_SIZE_ROWS:
        if (shaft_diameter_mm >= d_min if d_min == 6 else shaft_diameter_mm > d_min) and shaft_diameter_mm <= d_max:
            return ParallelKeySize(
                d_min, d_max, b, h, l_min, l_max,
                "GB/T 1095-2003", "BK-MD11-1to4", "表6-1", 115, 119
            )
    raise ValueError("no Table 6-1 key size matches the shaft diameter")


def select_standard_parallel_key_length(
    shaft_diameter_mm: float,
    maximum_hub_length_mm: float,
) -> int:
    """Select the longest standard key length not exceeding hub/table limits."""
    if not isfinite(maximum_hub_length_mm) or maximum_hub_length_mm <= 0:
        raise ValueError("maximum_hub_length_mm must be finite and > 0")
    size = select_parallel_key_size(shaft_diameter_mm)
    upper = min(maximum_hub_length_mm, size.key_length_max_mm)
    candidates = [
        length for length in _STANDARD_LENGTHS
        if size.key_length_min_mm <= length <= upper
    ]
    if not candidates:
        raise ValueError("hub length is too short for a standard key in the Table 6-1 length range")
    return max(candidates)


def calculate_parallel_key_working_length(
    key_type: str,
    nominal_length_mm: float,
    width_b_mm: float,
) -> float:
    """Calculate effective working length: A round-end L-b; B square-end L; C one-round-end L-b/2."""
    if key_type not in ("A", "B", "C"):
        raise ValueError("key_type must be A, B or C")
    if not isfinite(nominal_length_mm) or nominal_length_mm <= 0:
        raise ValueError("nominal_length_mm must be finite and > 0")
    if not isfinite(width_b_mm) or width_b_mm <= 0:
        raise ValueError("width_b_mm must be finite and > 0")
    reduction = {"A": width_b_mm, "B": 0.0, "C": 0.5 * width_b_mm}[key_type]
    working = nominal_length_mm - reduction
    if working <= 0:
        raise ValueError("key working length must be > 0")
    return working


def select_key_allowable_pressure_range(
    weakest_material_class: str,
    load_condition: str,
) -> KeyAllowablePressureRange:
    """Select [sigma_bs] range from Table 6-2 based on weakest connected material."""
    key = (weakest_material_class, load_condition)
    if key not in _ALLOWABLE_PRESSURE:
        raise ValueError("unsupported material class or load condition")
    lo, hi = _ALLOWABLE_PRESSURE[key]
    return KeyAllowablePressureRange(
        weakest_material_class, load_condition, lo, hi,
        "BK-MD11-1to4", "表6-2", 116, 120
    )


def calculate_parallel_key_strength_check(
    torque_nm: float,
    shaft_diameter_mm: float,
    width_b_mm: float,
    height_h_mm: float,
    nominal_length_mm: float,
    key_type: str,
    allowable_compressive_stress_mpa: float,
    *,
    allowable_shear_stress_mpa: float | None = None,
) -> ParallelKeyStrengthCheck:
    """Check key working-face pressure per Eq. (6-1); optional supplementary shear check.

    sigma_bs = 4000*T/(h*l*d) for T in N·m and dimensions in mm.
    tau = 2000*T/(b*l*d) is returned as a supplementary engineering check
    when an explicit allowable shear stress is provided.
    """
    values = {
        "torque_nm": torque_nm,
        "shaft_diameter_mm": shaft_diameter_mm,
        "width_b_mm": width_b_mm,
        "height_h_mm": height_h_mm,
        "nominal_length_mm": nominal_length_mm,
        "allowable_compressive_stress_mpa": allowable_compressive_stress_mpa,
    }
    for name, value in values.items():
        if not isfinite(value) or value <= 0:
            raise ValueError(f"{name} must be finite and > 0")
    if allowable_shear_stress_mpa is not None:
        if not isfinite(allowable_shear_stress_mpa) or allowable_shear_stress_mpa <= 0:
            raise ValueError("allowable_shear_stress_mpa must be finite and > 0")
    working = calculate_parallel_key_working_length(
        key_type, nominal_length_mm, width_b_mm
    )
    contact_height = 0.5 * height_h_mm
    sigma = 4000.0 * torque_nm / (height_h_mm * working * shaft_diameter_mm)
    tau = 2000.0 * torque_nm / (width_b_mm * working * shaft_diameter_mm)
    pressure_passes = sigma <= allowable_compressive_stress_mpa
    shear_performed = allowable_shear_stress_mpa is not None
    shear_passes = tau <= allowable_shear_stress_mpa if shear_performed else None
    passes = pressure_passes and (shear_passes if shear_performed else True)
    return ParallelKeyStrengthCheck(
        key_type, nominal_length_mm, working, torque_nm,
        shaft_diameter_mm, width_b_mm, height_h_mm, contact_height,
        sigma, allowable_compressive_stress_mpa, pressure_passes,
        tau, allowable_shear_stress_mpa, shear_performed, shear_passes, passes
    )
