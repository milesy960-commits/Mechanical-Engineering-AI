"""Ordinary V-belt selection and geometry calculations from Chapter 8.

Source: 《机械设计》第十一版, printed pages 157–169 (PDF physical pages 160–172).
Power-rating table values P0 and deltaP0 are explicit inputs pending full digitization.
"""
from dataclasses import dataclass
from math import ceil, isfinite, pi, sin


@dataclass(frozen=True)
class VbeltGeometry:
    belt_speed_m_s: float
    driven_speed_rpm: float
    theoretical_belt_length_mm: float
    actual_center_distance_mm: float
    center_distance_min_mm: float
    center_distance_max_mm: float
    small_pulley_wrap_angle_deg: float
    transmission_ratio: float


@dataclass(frozen=True)
class VbeltCapacity:
    design_power_kw: float
    rated_power_per_belt_kw: float
    belt_count: int
    initial_tension_per_belt_n: float
    shaft_load_n: float


_MINIMUM_DIAMETERS = {
    "Y": 20.0, "Z": 50.0, "A": 75.0, "B": 125.0,
    "C": 200.0, "D": 355.0, "E": 500.0,
}
_STANDARD_DIAMETERS = {
    "Y": (20, 22.4, 25, 28, 31.5, 35.5, 40, 45, 50, 56, 63, 71, 80, 90, 100, 112, 125),
    "Z": (50, 56, 63, 71, 75, 80, 90, 100, 112, 125, 132, 140, 150, 160, 180, 200, 224, 250, 280, 315, 355, 400, 500, 630),
    "A": (75, 80, 85, 90, 95, 100, 106, 112, 118, 125, 132, 140, 150, 160, 180, 200, 224, 250, 280, 315, 355, 400, 450, 500, 560, 630, 710, 800),
    "B": (125, 132, 140, 150, 160, 170, 180, 200, 224, 250, 280, 315, 355, 400, 450, 500, 560, 600, 630, 710, 750, 800, 900, 1000, 1120),
    "C": (200, 212, 224, 236, 250, 265, 280, 300, 315, 335, 355, 400, 450, 500, 560, 600, 630, 710, 750, 800, 900, 1000, 1120, 1250, 1400, 1600, 2000),
    "D": (355, 375, 400, 425, 450, 475, 500, 560, 600, 630, 710, 750, 800, 900, 1000, 1060, 1120, 1250, 1400, 1500, 1600, 1800, 2000),
    "E": (500, 530, 560, 600, 630, 670, 710, 800, 900, 1000, 1120, 1250, 1400, 1500, 1600, 1800, 2000, 2240, 2500),
}
_LINEAR_MASS = {"Y": 0.023, "Z": 0.060, "A": 0.105, "B": 0.170, "C": 0.300, "D": 0.630, "E": 0.970}
_KA_TABLE = {
    "very_small": {"light": (1.0, 1.1, 1.2), "heavy": (1.1, 1.2, 1.3)},
    "small": {"light": (1.1, 1.2, 1.3), "heavy": (1.2, 1.3, 1.4)},
    "moderate": {"light": (1.2, 1.3, 1.4), "heavy": (1.4, 1.5, 1.6)},
    "large": {"light": (1.3, 1.4, 1.5), "heavy": (1.5, 1.6, 1.8)},
}
_K_ALPHA = (
    (83, 0.65), (91, 0.70), (99, 0.73), (106, 0.77),
    (113, 0.80), (120, 0.82), (127, 0.85), (133, 0.87),
    (139, 0.89), (145, 0.91), (151, 0.93), (157, 0.94),
    (163, 0.96), (169, 0.97), (174, 0.99), (180, 1.00),
)


def _positive(name: str, value: float) -> None:
    if not isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be finite and > 0")


def select_vbelt_service_factor(
    load_variation: str,
    start_type: str,
    daily_work_hours: float,
) -> float:
    """Lookup Table 8-8 KA using load variation, start severity and daily hours."""
    if load_variation not in _KA_TABLE:
        raise ValueError("load_variation must be very_small, small, moderate or large")
    if start_type not in ("light", "heavy"):
        raise ValueError("start_type must be light or heavy")
    _positive("daily_work_hours", daily_work_hours)
    index = 0 if daily_work_hours < 10 else (1 if daily_work_hours <= 16 else 2)
    return _KA_TABLE[load_variation][start_type][index]


def select_vbelt_minimum_diameter(belt_type: str) -> float:
    """Lookup minimum small-pulley reference diameter from Table 8-7."""
    if belt_type not in _MINIMUM_DIAMETERS:
        raise ValueError("unsupported ordinary V-belt type")
    return _MINIMUM_DIAMETERS[belt_type]


def select_standard_vbelt_pulley_diameter(
    belt_type: str,
    target_diameter_mm: float,
) -> float:
    """Choose the first Table 8-9 standard diameter >= target and belt minimum."""
    _positive("target_diameter_mm", target_diameter_mm)
    if belt_type not in _STANDARD_DIAMETERS:
        raise ValueError("unsupported ordinary V-belt type")
    minimum = select_vbelt_minimum_diameter(belt_type)
    target = max(target_diameter_mm, minimum)
    for diameter in _STANDARD_DIAMETERS[belt_type]:
        if diameter >= target:
            return float(diameter)
    raise ValueError("target diameter exceeds the Table 8-9 standard series")


def select_vbelt_linear_mass(belt_type: str) -> float:
    """Lookup belt linear mass q from Table 8-3, kg/m."""
    if belt_type not in _LINEAR_MASS:
        raise ValueError("unsupported ordinary V-belt type")
    return _LINEAR_MASS[belt_type]


def select_vbelt_wrap_angle_factor(wrap_angle_deg: float) -> float:
    """Interpolate Table 8-6 K_alpha between 83 and 180 degrees; no extrapolation."""
    if not isfinite(wrap_angle_deg) or not 83 <= wrap_angle_deg <= 180:
        raise ValueError("wrap_angle_deg must be within Table 8-6 range 83–180 degrees")
    for i in range(len(_K_ALPHA) - 1):
        a0, k0 = _K_ALPHA[i]
        a1, k1 = _K_ALPHA[i + 1]
        if wrap_angle_deg == a0:
            return k0
        if wrap_angle_deg <= a1:
            f = (wrap_angle_deg - a0) / (a1 - a0)
            return k0 + f * (k1 - k0)
    return 1.0


def calculate_vbelt_design_power(
    transmitted_power_kw: float,
    service_factor_KA: float,
) -> float:
    """Calculate Pca=KA*P, textbook Eq. (8-21)."""
    _positive("transmitted_power_kw", transmitted_power_kw)
    _positive("service_factor_KA", service_factor_KA)
    return transmitted_power_kw * service_factor_KA


def calculate_vbelt_speed(
    small_pulley_diameter_mm: float,
    small_pulley_speed_rpm: float,
) -> float:
    """Calculate v=pi*d*n/60000, m/s."""
    _positive("small_pulley_diameter_mm", small_pulley_diameter_mm)
    _positive("small_pulley_speed_rpm", small_pulley_speed_rpm)
    return pi * small_pulley_diameter_mm * small_pulley_speed_rpm / 60000.0


def calculate_vbelt_driven_speed(
    driver_speed_rpm: float,
    driver_diameter_mm: float,
    driven_diameter_mm: float,
    elastic_slip_fraction: float,
) -> float:
    """Calculate n2=n1*d1/d2*(1-epsilon)."""
    _positive("driver_speed_rpm", driver_speed_rpm)
    _positive("driver_diameter_mm", driver_diameter_mm)
    _positive("driven_diameter_mm", driven_diameter_mm)
    if not isfinite(elastic_slip_fraction) or not 0 <= elastic_slip_fraction < 1:
        raise ValueError("elastic_slip_fraction must satisfy 0<=epsilon<1")
    return driver_speed_rpm * driver_diameter_mm / driven_diameter_mm * (1.0 - elastic_slip_fraction)


def calculate_vbelt_preliminary_center_distance_range(
    small_diameter_mm: float,
    large_diameter_mm: float,
) -> tuple[float, float]:
    """Return 0.7(d1+d2)<=a0<=2(d1+d2), Eq. (8-20)."""
    _positive("small_diameter_mm", small_diameter_mm)
    _positive("large_diameter_mm", large_diameter_mm)
    total = small_diameter_mm + large_diameter_mm
    return 0.7 * total, 2.0 * total


def calculate_vbelt_theoretical_length(
    preliminary_center_distance_mm: float,
    small_diameter_mm: float,
    large_diameter_mm: float,
) -> float:
    """Calculate Ld0=2a0+pi/2(d1+d2)+(d2-d1)^2/(4a0), Eq. (8-22)."""
    _positive("preliminary_center_distance_mm", preliminary_center_distance_mm)
    _positive("small_diameter_mm", small_diameter_mm)
    _positive("large_diameter_mm", large_diameter_mm)
    a = preliminary_center_distance_mm
    return (
        2.0 * a
        + pi / 2.0 * (small_diameter_mm + large_diameter_mm)
        + (large_diameter_mm - small_diameter_mm) ** 2 / (4.0 * a)
    )


def calculate_vbelt_actual_center_distance(
    preliminary_center_distance_mm: float,
    standard_belt_length_mm: float,
    theoretical_belt_length_mm: float,
) -> float:
    """Calculate a≈a0+(Ld-Ld0)/2, Eq. (8-23)."""
    _positive("preliminary_center_distance_mm", preliminary_center_distance_mm)
    _positive("standard_belt_length_mm", standard_belt_length_mm)
    _positive("theoretical_belt_length_mm", theoretical_belt_length_mm)
    actual = preliminary_center_distance_mm + (
        standard_belt_length_mm - theoretical_belt_length_mm
    ) / 2.0
    if actual <= 0:
        raise ValueError("calculated actual center distance must be > 0")
    return actual


def calculate_vbelt_center_distance_adjustment_range(
    actual_center_distance_mm: float,
    standard_belt_length_mm: float,
) -> tuple[float, float]:
    """Return installation adjustment range a-0.015Ld to a+0.02Ld."""
    _positive("actual_center_distance_mm", actual_center_distance_mm)
    _positive("standard_belt_length_mm", standard_belt_length_mm)
    return (
        actual_center_distance_mm - 0.015 * standard_belt_length_mm,
        actual_center_distance_mm + 0.02 * standard_belt_length_mm,
    )


def calculate_vbelt_small_pulley_wrap_angle(
    small_diameter_mm: float,
    large_diameter_mm: float,
    center_distance_mm: float,
) -> float:
    """Calculate alpha1≈180-57.3(d2-d1)/a, degrees."""
    _positive("small_diameter_mm", small_diameter_mm)
    _positive("large_diameter_mm", large_diameter_mm)
    _positive("center_distance_mm", center_distance_mm)
    angle = 180.0 - 57.3 * (large_diameter_mm - small_diameter_mm) / center_distance_mm
    if not 0 < angle <= 180:
        raise ValueError("calculated small-pulley wrap angle is outside (0,180]")
    return angle


def calculate_vbelt_corrected_power_per_belt(
    basic_power_kw: float,
    ratio_power_increment_kw: float,
    wrap_angle_factor: float,
    length_factor: float,
) -> float:
    """Calculate Pr=(P0+deltaP0)*Kalpha*KL, Eq. (8-19)."""
    for name, value in (
        ("basic_power_kw", basic_power_kw),
        ("wrap_angle_factor", wrap_angle_factor),
        ("length_factor", length_factor),
    ):
        _positive(name, value)
    if not isfinite(ratio_power_increment_kw) or ratio_power_increment_kw < 0:
        raise ValueError("ratio_power_increment_kw must be finite and >= 0")
    return (basic_power_kw + ratio_power_increment_kw) * wrap_angle_factor * length_factor


def calculate_vbelt_count(
    design_power_kw: float,
    corrected_power_per_belt_kw: float,
) -> int:
    """Calculate z=ceil(Pca/Pr)."""
    _positive("design_power_kw", design_power_kw)
    _positive("corrected_power_per_belt_kw", corrected_power_per_belt_kw)
    return int(ceil(design_power_kw / corrected_power_per_belt_kw))


def calculate_vbelt_initial_tension(
    design_power_kw: float,
    wrap_angle_factor: float,
    belt_count: int,
    belt_speed_m_s: float,
    linear_mass_kg_m: float,
) -> float:
    """Calculate initial tension F0 per belt using textbook design relation."""
    _positive("design_power_kw", design_power_kw)
    _positive("wrap_angle_factor", wrap_angle_factor)
    _positive("belt_speed_m_s", belt_speed_m_s)
    _positive("linear_mass_kg_m", linear_mass_kg_m)
    if not isinstance(belt_count, int) or isinstance(belt_count, bool) or belt_count <= 0:
        raise ValueError("belt_count must be a positive integer")
    if wrap_angle_factor >= 2.5:
        raise ValueError("wrap_angle_factor must be <2.5")
    return (
        500.0 * (2.5 - wrap_angle_factor) * design_power_kw
        / (wrap_angle_factor * belt_count * belt_speed_m_s)
        + linear_mass_kg_m * belt_speed_m_s**2
    )


def calculate_vbelt_shaft_load(
    belt_count: int,
    initial_tension_per_belt_n: float,
    small_pulley_wrap_angle_deg: float,
) -> float:
    """Calculate shaft pressure force Fp=2*z*F0*sin(alpha1/2), Eq. (8-31)."""
    if not isinstance(belt_count, int) or isinstance(belt_count, bool) or belt_count <= 0:
        raise ValueError("belt_count must be a positive integer")
    _positive("initial_tension_per_belt_n", initial_tension_per_belt_n)
    if not isfinite(small_pulley_wrap_angle_deg) or not 0 < small_pulley_wrap_angle_deg <= 180:
        raise ValueError("small_pulley_wrap_angle_deg must be within (0,180]")
    from math import radians
    return 2.0 * belt_count * initial_tension_per_belt_n * sin(radians(small_pulley_wrap_angle_deg / 2.0))
