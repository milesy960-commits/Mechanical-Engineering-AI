"""Ordinary V-belt design equations from 《机械设计》第十一版, Chapter 8.

The calculator implements the equations but deliberately does not guess table
values. Belt section, P0, ΔP0, Ka, KL, application factor KA, belt mass q,
slip ratio and standard belt length must be selected from the applicable
textbook tables/catalogue and passed explicitly.
"""
from dataclasses import dataclass
from math import ceil, isfinite, pi, sin, radians


@dataclass(frozen=True)
class VBeltGeometry:
    """Geometric and kinematic result for an ordinary V-belt drive."""
    belt_speed_m_s: float
    actual_speed_ratio: float
    theoretical_belt_length_mm: float
    actual_center_distance_mm: float
    center_distance_min_mm: float
    center_distance_max_mm: float
    small_pulley_wrap_angle_deg: float
    belt_speed_within_recommended_range: bool
    wrap_angle_meets_minimum: bool
    center_distance_within_adjustment_range: bool
    source_id: str
    formula_ids: tuple[str, ...]
    printed_pages: tuple[int, ...]
    pdf_pages: tuple[int, ...]


@dataclass(frozen=True)
class VBeltPowerCapacity:
    design_power_kw: float
    single_belt_rated_power_kw: float
    required_belt_count_exact: float
    selected_belt_count: int
    total_rated_capacity_kw: float
    capacity_margin_kw: float
    source_id: str
    formula_ids: tuple[str, ...]
    printed_pages: tuple[int, ...]
    pdf_pages: tuple[int, ...]


@dataclass(frozen=True)
class VBeltTensionResult:
    initial_tension_per_belt_n: float
    shaft_pressure_force_n: float
    source_id: str
    formula_ids: tuple[str, ...]
    printed_pages: tuple[int, ...]
    pdf_pages: tuple[int, ...]


def calculate_v_belt_design_power(
    transmitted_power_kw: float,
    application_factor: float,
) -> float:
    """Calculate Pca = KA * P, textbook Eq. (8-21)."""
    if not isfinite(transmitted_power_kw) or transmitted_power_kw <= 0:
        raise ValueError("transmitted_power_kw must be finite and > 0")
    if not isfinite(application_factor) or application_factor <= 0:
        raise ValueError("application_factor must be finite and > 0")
    return transmitted_power_kw * application_factor


def calculate_v_belt_geometry(
    driver_speed_rpm: float,
    small_pulley_diameter_mm: float,
    large_pulley_diameter_mm: float,
    preliminary_center_distance_mm: float,
    standard_belt_length_mm: float,
    slip_ratio: float,
) -> VBeltGeometry:
    """Calculate V-belt speed, ratio, length, actual center distance and wrap.

    Equations: v=pi*d1*n1/60000; i=n1/n2=d2/[d1*(1-epsilon)];
    Ld0=2*a0+pi/2*(d1+d2)+(d2-d1)^2/(4*a0);
    a=a0+(Ld-Ld0)/2; a_min=a-0.015*Ld; a_max=a+0.02*Ld;
    alpha1=180-57.3*(d2-d1)/a.

    Textbook recommended ranges: 0.7(d1+d2)<=a0<=2(d1+d2),
    belt speed 5–25 m/s (maximum 30 m/s), and alpha1>=120 degrees.
    """
    values = {
        "driver_speed_rpm": driver_speed_rpm,
        "small_pulley_diameter_mm": small_pulley_diameter_mm,
        "large_pulley_diameter_mm": large_pulley_diameter_mm,
        "preliminary_center_distance_mm": preliminary_center_distance_mm,
        "standard_belt_length_mm": standard_belt_length_mm,
        "slip_ratio": slip_ratio,
    }
    for name, value in values.items():
        if not isfinite(value):
            raise ValueError(f"{name} must be finite")
    for name in (
        "driver_speed_rpm", "small_pulley_diameter_mm",
        "large_pulley_diameter_mm", "preliminary_center_distance_mm",
        "standard_belt_length_mm",
    ):
        if values[name] <= 0:
            raise ValueError(f"{name} must be > 0")
    if not 0 <= slip_ratio < 1:
        raise ValueError("slip_ratio must satisfy 0 <= epsilon < 1")
    if large_pulley_diameter_mm <= small_pulley_diameter_mm:
        raise ValueError("large pulley diameter must exceed small pulley diameter")

    d1 = small_pulley_diameter_mm
    d2 = large_pulley_diameter_mm
    a0 = preliminary_center_distance_mm
    ld = standard_belt_length_mm
    v = pi * d1 * driver_speed_rpm / 60000.0
    ratio = d2 / (d1 * (1.0 - slip_ratio))
    ld0 = (
        2.0 * a0
        + pi / 2.0 * (d1 + d2)
        + (d2 - d1) ** 2 / (4.0 * a0)
    )
    a = a0 + (ld - ld0) / 2.0
    if a <= 0:
        raise ValueError("selected belt length produces non-positive center distance")
    a_min = a - 0.015 * ld
    a_max = a + 0.02 * ld
    alpha1 = 180.0 - 57.3 * (d2 - d1) / a
    a0_ok = 0.7 * (d1 + d2) <= a0 <= 2.0 * (d1 + d2)
    return VBeltGeometry(
        v, ratio, ld0, a, a_min, a_max, alpha1,
        5.0 <= v <= 25.0, alpha1 >= 120.0,
        a_min <= a <= a_max and a0_ok,
        "BK-MD11-1to4", ("式(8-13)", "式(8-15)", "式(8-20)",
                         "式(8-22)", "式(8-23)", "式(8-24)", "式(8-25)"),
        (162, 163, 167, 170), (165, 166, 170, 173)
    )


def calculate_v_belt_power_capacity(
    design_power_kw: float,
    base_rated_power_per_belt_kw: float,
    additional_power_per_belt_kw: float,
    wrap_angle_factor: float,
    length_factor: float,
) -> VBeltPowerCapacity:
    """Calculate Pr=(P0+ΔP0)KaKL and required belt count z=Pca/Pr.

    P0 and ΔP0 are looked up from Tables 8-4/8-5; Ka and KL from Tables 8-6
    and 8-7. The caller must provide exact applicable table values.
    """
    values = {
        "design_power_kw": design_power_kw,
        "base_rated_power_per_belt_kw": base_rated_power_per_belt_kw,
        "additional_power_per_belt_kw": additional_power_per_belt_kw,
        "wrap_angle_factor": wrap_angle_factor,
        "length_factor": length_factor,
    }
    for name, value in values.items():
        if not isfinite(value) or value <= 0:
            raise ValueError(f"{name} must be finite and > 0")
    rated = (
        base_rated_power_per_belt_kw + additional_power_per_belt_kw
    ) * wrap_angle_factor * length_factor
    if rated <= 0:
        raise ValueError("single-belt rated power must be > 0")
    exact_count = design_power_kw / rated
    count = ceil(exact_count)
    total_capacity = count * rated
    return VBeltPowerCapacity(
        design_power_kw, rated, exact_count, count, total_capacity,
        total_capacity - design_power_kw, "BK-MD11-1to4",
        ("式(8-19)", "式(8-21)", "式(8-26)"),
        (165, 167, 170), (168, 170, 173)
    )


def calculate_v_belt_tension_and_shaft_force(
    design_power_kw: float,
    wrap_angle_factor: float,
    selected_belt_count: int,
    belt_speed_m_s: float,
    belt_mass_per_length_kg_m: float,
    small_pulley_wrap_angle_deg: float,
) -> VBeltTensionResult:
    """Calculate initial tension F0 (Eq. 8-27) and shaft pressure force Fp (8-31)."""
    values = {
        "design_power_kw": design_power_kw,
        "wrap_angle_factor": wrap_angle_factor,
        "belt_speed_m_s": belt_speed_m_s,
        "belt_mass_per_length_kg_m": belt_mass_per_length_kg_m,
        "small_pulley_wrap_angle_deg": small_pulley_wrap_angle_deg,
    }
    for name, value in values.items():
        if not isfinite(value) or value <= 0:
            raise ValueError(f"{name} must be finite and > 0")
    if not isinstance(selected_belt_count, int) or isinstance(selected_belt_count, bool) or selected_belt_count <= 0:
        raise ValueError("selected_belt_count must be a positive integer")
    if wrap_angle_factor >= 2.5:
        raise ValueError("wrap_angle_factor must be < 2.5 for Eq. (8-27)")
    if small_pulley_wrap_angle_deg > 180:
        raise ValueError("small_pulley_wrap_angle_deg must be <= 180 degrees")

    f0 = (
        500.0 * (2.5 - wrap_angle_factor) * design_power_kw
        / (wrap_angle_factor * selected_belt_count * belt_speed_m_s)
        + belt_mass_per_length_kg_m * belt_speed_m_s**2
    )
    fp = (
        2.0 * selected_belt_count * f0
        * sin(radians(small_pulley_wrap_angle_deg / 2.0))
    )
    return VBeltTensionResult(
        f0, fp, "BK-MD11-1to4", ("式(8-27)", "式(8-31)"),
        (170, 171), (173, 174)
    )
