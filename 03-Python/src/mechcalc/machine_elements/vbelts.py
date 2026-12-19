"""Ordinary V-belt selection and geometry calculations from Chapter 8.

Source: 《机械设计》第十一版, printed pages 157–169 (PDF physical pages 160–172).
Tables 8-2/8-4/8-5/8-6/8-8 provide exact or interpolated lookups for KL, P0, deltaP0, Kalpha and KA.
"""
from dataclasses import dataclass
from math import ceil, isfinite, pi, sin


@dataclass(frozen=True)
class VbeltLengthFactor:
    belt_type: str
    standard_length_mm: float
    length_factor: float
    source_id: str
    table_id: str
    printed_page: int
    pdf_page: int
    warning: str | None = None


@dataclass(frozen=True)
class VbeltRatedPower:
    belt_type: str
    small_pulley_diameter_mm: float
    driver_speed_rpm: float
    transmission_ratio: float
    small_pulley_wrap_angle_deg: float
    standard_belt_length_mm: float
    basic_power_P0_kw: float
    additional_power_deltaP0_kw: float
    wrap_angle_factor_Kalpha: float
    length_factor_KL: float
    rated_power_per_belt_kw: float
    source_id: str
    table_ids: tuple[str, ...]
    printed_pages: tuple[int, ...]
    pdf_pages: tuple[int, ...]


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
class VbeltDesignCapacity:
    design_power_kw: float
    basic_power_kw: float
    increment_power_kw: float
    wrap_angle_factor: float
    length_factor: float
    corrected_power_per_belt_kw: float
    belt_count: int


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

_P0_SPEEDS = (400, 700, 800, 960, 1200, 1450, 1600, 2000, 2400, 2800)
_P0_TABLE = _P0_TABLE = {belt_type: {int(diameter): row for diameter, row in rows.items()} for belt_type, rows in {"Z":{"50":[0.06,0.09,0.1,0.12,0.14,0.16,0.17,0.2,0.22,0.26],"56":[0.06,0.11,0.12,0.14,0.17,0.19,0.2,0.25,0.3,0.33],"63":[0.08,0.13,0.15,0.18,0.22,0.25,0.27,0.32,0.37,0.41],"71":[0.09,0.17,0.2,0.23,0.27,0.3,0.33,0.39,0.46,0.5],"80":[0.14,0.2,0.22,0.26,0.3,0.35,0.39,0.44,0.5,0.56],"90":[0.14,0.22,0.24,0.28,0.33,0.36,0.4,0.48,0.54,0.6]},"A":{"75":[0.38,0.58,0.64,0.73,0.86,0.98,1.05,1.21,1.35,1.47],"90":[0.53,0.84,0.93,1.06,1.27,1.47,1.58,1.85,2.09,2.3],"100":[0.64,1.01,1.12,1.28,1.54,1.78,1.92,2.26,2.56,2.83],"112":[0.76,1.21,1.34,1.54,1.86,2.15,2.32,2.74,3.11,3.44],"125":[0.89,1.42,1.58,1.82,2.2,2.55,2.75,3.25,3.69,4.08],"140":[1.04,1.66,1.86,2.14,2.58,2.99,3.23,3.81,4.33,4.77],"160":[1.23,1.98,2.21,2.55,3.08,3.57,3.85,4.54,5.14,5.64],"180":[1.42,2.29,2.56,2.95,3.56,4.13,4.45,5.23,5.89,6.42]},"B":{"125":[1.13,1.75,1.93,2.19,2.59,2.94,3.13,3.58,3.92,4.17],"140":[1.4,2.18,2.41,2.75,3.27,3.73,3.99,4.58,5.05,5.38],"160":[1.74,2.74,3.04,3.48,4.15,4.75,5.09,5.86,6.46,6.88],"180":[2.08,3.29,3.66,4.19,5.01,5.74,6.14,7.07,7.77,8.23],"200":[2.42,3.84,4.27,4.89,5.84,6.7,7.16,8.21,8.97,9.41],"224":[2.81,4.48,4.99,5.71,6.82,7.8,8.33,9.49,10.26,10.61],"250":[3.24,5.16,5.74,6.57,7.84,8.94,9.52,10.75,11.46,11.59],"280":[3.72,5.92,6.59,7.54,8.96,10.17,10.79,12.02,12.56,12.29]},"C":{"200":[3.39,5.19,5.72,6.46,7.53,8.41,8.85,9.67,9.93,9.6],"224":[4.14,6.4,7.07,7.99,9.36,10.48,11.03,12.06,12.35,11.82],"250":[4.93,7.67,8.49,9.62,11.26,12.61,13.27,14.41,14.58,13.65],"280":[5.84,9.12,10.09,11.43,13.37,14.93,15.66,16.8,16.62,14.94],"315":[6.87,10.76,11.9,13.47,15.7,17.42,18.18,19.1,18.21,15.23],"355":[8.04,12.57,13.89,15.7,18.19,19.98,20.69,21.05,18.89,None],"400":[9.32,14.55,16.05,18.06,20.74,22.46,22.99,22.28,18.03,None],"450":[10.72,16.66,18.32,20.51,23.24,24.68,24.84,22.33,None,None]},"D":{"355":[12.25,18.21,19.77,21.7,23.74,24.18,23.58,None,None,None],"400":[15.03,22.46,24.39,26.75,29.11,29.27,28.18,None,None,None],"450":[18.05,26.99,29.26,31.96,34.33,33.67,31.64,None,None,None],"500":[21,31.3,33.83,36.7,38.68,36.63,33.2,None,None,None],"560":[24.45,36.16,38.89,41.73,42.67,38.09,32.3,None,None,None],"630":[28.35,41.41,44.19,46.64,45.48,36.62,27.04,None,None,None],"710":[32.66,46.78,49.36,50.84,45.99,30.31,None,None,None,None],"800":[37.28,51.99,53.96,53.61,42.77,None,None,None,None,None]}}.items()}


_P0_INCREMENT_SPEEDS = (400, 700, 800, 950, 1200, 1450, 1600, 2000, 2400, 2800)
_P0_INCREMENT_TABLE = {"Z":{"1.00-1.01":[0,0,0,0,0,0,0,0,0,0],"1.02-1.04":[0,0,0,0,0,0,0.01,0.01,0.01,0.01],"1.05-1.08":[0,0,0,0,0.01,0.01,0.01,0.01,0.02,0.02],"1.09-1.12":[0,0,0,0.01,0.01,0.01,0.01,0.02,0.02,0.02],"1.13-1.18":[0,0,0.01,0.01,0.01,0.01,0.01,0.02,0.02,0.03],"1.19-1.24":[0,0,0.01,0.01,0.01,0.02,0.02,0.02,0.03,0.03],"1.25-1.34":[0,0.01,0.01,0.01,0.02,0.02,0.02,0.02,0.03,0.03],"1.35-1.50":[0,0.01,0.01,0.02,0.02,0.02,0.02,0.03,0.03,0.04],"1.51-1.99":[0.01,0.01,0.02,0.02,0.02,0.02,0.03,0.03,0.04,0.04],">=2.00":[0.01,0.02,0.02,0.02,0.03,0.03,0.03,0.04,0.04,0.04]},"A":{"1.00-1.01":[0,0,0,0,0,0,0,0,0,0],"1.02-1.04":[0,0,0,0,0,0,0,0,0,0],"1.05-1.08":[0.01,0.02,0.02,0.03,0.03,0.04,0.04,0.05,0.07,0.08],"1.09-1.12":[0.02,0.03,0.03,0.04,0.05,0.06,0.06,0.08,0.1,0.11],"1.13-1.18":[0.02,0.04,0.04,0.05,0.07,0.08,0.09,0.11,0.13,0.15],"1.19-1.24":[0.03,0.05,0.05,0.06,0.08,0.1,0.11,0.14,0.16,0.19],"1.25-1.34":[0.03,0.06,0.07,0.08,0.1,0.12,0.13,0.16,0.2,0.23],"1.35-1.51":[0.04,0.07,0.08,0.09,0.11,0.14,0.15,0.19,0.23,0.27],"1.52-1.99":[0.04,0.08,0.09,0.1,0.13,0.16,0.17,0.22,0.26,0.31],">=2.00":[0.05,0.09,0.1,0.12,0.15,0.18,0.2,0.25,0.29,0.34]},"B":{"1.00-1.01":[0,0,0,0,0,0,0,0,0,0],"1.02-1.04":[0,0,0,0,0,0,0,0,0,0],"1.05-1.08":[0.03,0.05,0.06,0.07,0.09,0.1,0.12,0.14,0.17,0.2],"1.09-1.12":[0.04,0.07,0.08,0.1,0.13,0.15,0.17,0.21,0.25,0.3],"1.13-1.18":[0.06,0.1,0.12,0.14,0.17,0.21,0.23,0.29,0.35,0.4],"1.19-1.24":[0.07,0.13,0.14,0.17,0.22,0.26,0.29,0.36,0.43,0.51],"1.25-1.34":[0.09,0.15,0.17,0.21,0.26,0.31,0.35,0.43,0.52,0.61],"1.35-1.51":[0.1,0.18,0.2,0.24,0.3,0.37,0.4,0.51,0.61,0.71],"1.52-1.99":[0.12,0.2,0.23,0.27,0.35,0.42,0.46,0.58,0.69,0.81],">=2.00":[0.13,0.23,0.26,0.31,0.39,0.47,0.52,0.65,0.78,0.91]},"C":{"1.00-1.01":[0,0,0,0,0,0,0,None,None,None],"1.02-1.04":[0.02,0.03,0.03,0.04,0.05,0.06,0.06,None,None,None],"1.05-1.08":[0.08,0.14,0.16,0.19,0.24,0.29,0.32,0.4,0.48,0.56],"1.09-1.12":[0.12,0.2,0.23,0.28,0.35,0.42,0.47,0.58,0.7,0.81],"1.13-1.18":[0.16,0.28,0.32,0.38,0.48,0.58,0.64,0.8,0.96,1.12],"1.19-1.24":[0.2,0.35,0.4,0.47,0.6,0.72,0.8,1,1.2,1.4],"1.25-1.34":[0.24,0.42,0.48,0.57,0.72,0.87,0.96,1.19,1.43,1.67],"1.35-1.51":[0.28,0.49,0.56,0.66,0.84,1.01,1.12,1.39,1.67,1.95],"1.52-1.99":[0.32,0.56,0.64,0.76,0.96,1.16,1.28,1.59,1.91,2.23],">=2.00":[0.36,0.63,0.72,0.85,1.08,1.3,1.43,1.79,2.15,2.51]},"D":{"1.00-1.01":[0,0,0,0,0,0,0,None,None,None],"1.02-1.04":[0.02,0.03,0.03,0.04,0.05,0.06,0.06,None,None,None],"1.05-1.08":[0.28,0.5,0.57,0.68,0.85,1.03,1.14,None,None,None],"1.09-1.12":[0.42,0.73,0.83,0.99,1.25,1.51,1.67,None,None,None],"1.13-1.18":[0.57,1,1.14,1.35,1.71,2.07,2.28,None,None,None],"1.19-1.24":[0.71,1.25,1.43,1.69,2.14,2.59,2.85,None,None,None],"1.25-1.34":[0.86,1.5,1.71,2.03,2.57,3.1,3.42,None,None,None],"1.35-1.51":[1,1.75,2,2.37,3,3.62,4,None,None,None],"1.52-1.99":[1.14,2,2.28,2.71,3.43,4.14,4.57,None,None,None],">=2.00":[1.28,2.25,2.57,3.05,3.85,4.65,5.13,None,None,None]}}

_KA_TABLE = {
    "very_small": {"light": (1.0, 1.1, 1.2), "heavy": (1.1, 1.2, 1.3)},
    "small": {"light": (1.1, 1.2, 1.3), "heavy": (1.2, 1.3, 1.4)},
    "moderate": {"light": (1.2, 1.3, 1.4), "heavy": (1.4, 1.5, 1.6)},
    "large": {"light": (1.3, 1.4, 1.5), "heavy": (1.5, 1.6, 1.8)},
}

_LENGTH_FACTORS = {
    "Y": {200: 0.81, 224: 0.82, 250: 0.84, 280: 0.87, 315: 0.89, 355: 0.92, 400: 0.96, 450: 1.00, 500: 1.02},
    "Z": {405: 0.87, 475: 0.90, 530: 0.93, 625: 0.96, 700: 0.99, 780: 1.00, 920: 1.04, 1080: 1.07, 1330: 1.13, 1420: 1.14, 1540: 1.54},
    "A": {630: 0.81, 700: 0.83, 790: 0.85, 890: 0.87, 990: 0.89, 1100: 0.91, 1250: 0.93, 1430: 0.96, 1550: 0.98, 1640: 0.99, 1750: 1.00, 1940: 1.02, 2050: 1.04, 2200: 1.06, 2300: 1.07, 2480: 1.09, 2700: 1.10},
    "B": {930: 0.83, 1000: 0.84, 1100: 0.86, 1210: 0.87, 1370: 0.90, 1560: 0.92, 1760: 0.94, 1950: 0.97, 2180: 0.99, 2300: 1.01, 2500: 1.03, 2700: 1.04, 2870: 1.05, 3200: 1.07, 3600: 1.09, 4060: 1.13, 4430: 1.15, 4820: 1.17, 5370: 1.20, 6070: 1.24},
    "C": {1565: 0.82, 1760: 0.85, 1950: 0.87, 2195: 0.90, 2420: 0.92, 2715: 0.94, 2880: 0.95, 3080: 0.97, 3520: 0.99, 4060: 1.02, 4600: 1.05, 5380: 1.08, 6100: 1.11, 6815: 1.14, 7600: 1.17, 9100: 1.21, 10700: 1.24},
    "D": {2740: 0.82, 3100: 0.86, 3330: 0.87, 3730: 0.90, 4080: 0.91, 4620: 0.94, 5400: 0.97, 6100: 0.99, 6840: 1.02, 7620: 1.05, 9140: 1.08, 10700: 1.13, 12200: 1.16, 13700: 1.19, 15200: 1.21},
    "E": {4660: 0.91, 5040: 0.92, 5420: 0.94, 6100: 0.96, 6850: 0.99, 7650: 1.01, 9150: 1.05, 12230: 1.11, 13750: 1.15, 15280: 1.17, 16800: 1.19},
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




def _interpolate_table_speed(
    speed_rpm: float,
    speed_columns: tuple[int, ...],
    values: list[float | None],
    table_label: str,
) -> float:
    """Linear interpolation between adjacent speed columns; never extrapolate."""
    if not isfinite(speed_rpm) or speed_rpm < speed_columns[0] or speed_rpm > speed_columns[-1]:
        raise ValueError(f"speed_rpm is outside the {table_label} speed range")
    for index, column in enumerate(speed_columns):
        if speed_rpm == column:
            value = values[index]
            if value is None:
                raise ValueError(f"{table_label} has no value at this speed")
            return float(value)
        if speed_rpm < column:
            lower_speed = speed_columns[index - 1]
            lower_value = values[index - 1]
            upper_value = values[index]
            if lower_value is None or upper_value is None:
                raise ValueError(f"{table_label} has a blank cell bracketing this speed")
            fraction = (speed_rpm - lower_speed) / (column - lower_speed)
            return float(lower_value + fraction * (upper_value - lower_value))
    raise ValueError(f"no {table_label} value for this speed")


def select_vbelt_basic_power_per_belt(
    belt_type: str,
    small_pulley_diameter_mm: float,
    driver_speed_rpm: float,
) -> float:
    """Lookup Table 8-4 P0; interpolate linearly in speed only, no extrapolation.

    Textbook Example 8-3 interpolates 1440 r/min between the 1200 and
    1450 r/min columns. Pulley diameter remains an exact table row.
    """
    if belt_type not in _P0_TABLE:
        raise ValueError("Table 8-4 contains only Z, A, B, C and D belt rows")
    _positive("small_pulley_diameter_mm", small_pulley_diameter_mm)
    _positive("driver_speed_rpm", driver_speed_rpm)
    diameter = int(small_pulley_diameter_mm)
    if diameter != small_pulley_diameter_mm or diameter not in _P0_TABLE[belt_type]:
        raise ValueError("no exact Table 8-4 pulley-diameter row")
    return _interpolate_table_speed(
        driver_speed_rpm, _P0_SPEEDS, _P0_TABLE[belt_type][diameter], "Table 8-4 P0"
    )


def select_vbelt_power_increment(
    belt_type: str,
    transmission_ratio: float,
    driver_speed_rpm: float,
) -> float:
    """Lookup Table 8-5 ΔP0; interpolate linearly in speed only, no extrapolation.

    The transmission ratio must fall inside a printed ratio band. Textbook
    Example 8-3 interpolates 1440 r/min between the 1200 and 1450 columns.
    """
    if belt_type not in _P0_INCREMENT_TABLE:
        raise ValueError("Table 8-5 contains only Z, A, B, C and D belt rows")
    _positive("transmission_ratio", transmission_ratio)
    _positive("driver_speed_rpm", driver_speed_rpm)
    matched_band = None
    for band in _P0_INCREMENT_TABLE[belt_type]:
        if band.startswith(">="):
            lower = float(band[2:])
            if transmission_ratio >= lower:
                matched_band = band
                break
        else:
            lower_text, upper_text = band.split("-")
            if float(lower_text) <= transmission_ratio <= float(upper_text):
                matched_band = band
                break
    if matched_band is None:
        raise ValueError("transmission ratio is outside the Table 8-5 ratio bands")
    return _interpolate_table_speed(
        driver_speed_rpm, _P0_INCREMENT_SPEEDS,
        _P0_INCREMENT_TABLE[belt_type][matched_band], "Table 8-5 ΔP0"
    )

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


def select_vbelt_length_factor(
    belt_type: str,
    standard_belt_length_mm: float,
) -> VbeltLengthFactor:
    """Exact lookup of Table 8-2 standard length factor KL."""
    if belt_type not in _LENGTH_FACTORS:
        raise ValueError("unsupported ordinary V-belt type")
    _positive("standard_belt_length_mm", standard_belt_length_mm)
    length = int(standard_belt_length_mm)
    if length != standard_belt_length_mm or length not in _LENGTH_FACTORS[belt_type]:
        raise ValueError("length is not an exact Table 8-2 standard value for this belt type")
    warning = None
    if belt_type == "Z" and length == 1540:
        warning = (
            "The printed Table 8-2/GB/T 13575.1-2022 value is KL=1.54; "
            "this is unusually high and should be independently checked before design release."
        )
    return VbeltLengthFactor(
        belt_type, float(length), _LENGTH_FACTORS[belt_type][length],
        "BK-MD11-1to4", "表8-2", 157, 160, warning
    )



def calculate_vbelt_rated_power_from_tables(
    belt_type: str,
    small_pulley_diameter_mm: float,
    driver_speed_rpm: float,
    transmission_ratio: float,
    small_pulley_wrap_angle_deg: float,
    standard_belt_length_mm: float,
) -> VbeltRatedPower:
    """Resolve P0, ΔP0, Kα and KL from Chapter 8 tables and calculate Pr.

    Speed values are linearly interpolated between adjacent tabulated speed
    columns, matching textbook Example 8-3. Diameter, ratio-band and standard
    belt length selection remain constrained to their applicable table rows.
    """
    p0 = select_vbelt_basic_power_per_belt(
        belt_type, small_pulley_diameter_mm, driver_speed_rpm
    )
    delta_p0 = select_vbelt_power_increment(
        belt_type, transmission_ratio, driver_speed_rpm
    )
    k_alpha = select_vbelt_wrap_angle_factor(small_pulley_wrap_angle_deg)
    length_entry = select_vbelt_length_factor(belt_type, standard_belt_length_mm)
    rated = calculate_vbelt_corrected_power_per_belt(
        p0, delta_p0, k_alpha, length_entry.length_factor
    )
    return VbeltRatedPower(
        belt_type, small_pulley_diameter_mm, driver_speed_rpm,
        transmission_ratio, small_pulley_wrap_angle_deg,
        standard_belt_length_mm, p0, delta_p0, k_alpha,
        length_entry.length_factor, rated, "BK-MD11-1to4",
        ("表8-2", "表8-4", "表8-5", "表8-6"),
        (157, 163, 165, 166), (160, 166, 168, 169)
    )


def select_standard_vbelt_length(
    belt_type: str,
    minimum_required_length_mm: float,
) -> VbeltLengthFactor:
    """Choose the first listed standard belt length >= the calculated requirement."""
    if belt_type not in _LENGTH_FACTORS:
        raise ValueError("unsupported ordinary V-belt type")
    _positive("minimum_required_length_mm", minimum_required_length_mm)
    for length in sorted(_LENGTH_FACTORS[belt_type]):
        if length >= minimum_required_length_mm:
            return select_vbelt_length_factor(belt_type, length)
    raise ValueError("required length exceeds the Table 8-2 standard series")


def calculate_vbelt_design_capacity_from_tables(
    transmitted_power_kw: float,
    service_factor_KA: float,
    belt_type: str,
    small_pulley_diameter_mm: float,
    small_pulley_speed_rpm: float,
    transmission_ratio: float,
    wrap_angle_deg: float,
    standard_belt_length_mm: float,
) -> VbeltDesignCapacity:
    """Close the Table 8-2/8-4/8-5/8-6/8-8 single-belt capacity chain."""
    design_power = calculate_vbelt_design_power(
        transmitted_power_kw, service_factor_KA
    )
    p0 = select_vbelt_basic_power_per_belt(
        belt_type, small_pulley_diameter_mm, small_pulley_speed_rpm
    )
    delta_p0 = select_vbelt_power_increment(
        belt_type, transmission_ratio, small_pulley_speed_rpm
    )
    k_alpha = select_vbelt_wrap_angle_factor(wrap_angle_deg)
    k_length = select_vbelt_length_factor(
        belt_type, standard_belt_length_mm
    ).length_factor
    corrected = calculate_vbelt_corrected_power_per_belt(
        p0, delta_p0, k_alpha, k_length
    )
    count = calculate_vbelt_count(design_power, corrected)
    return VbeltDesignCapacity(
        design_power, p0, delta_p0, k_alpha, k_length, corrected, count
    )
