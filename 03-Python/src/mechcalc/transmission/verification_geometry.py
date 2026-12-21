"""Small deterministic relations not previously exposed as standalone APIs.

Feng/ Li, Mechanical Design Course Design, 6th ed., pp. 14, 16–17
(PDF 28, 30–31), Eqs. (2-6), (2-13); Pu et al., Mechanical Design,
11th ed., Example 10-1, printed pp. 222–226 (PDF 225–229).
Positive magnitudes only; gear geometry is standard external spur gearing.
"""
from math import isfinite


def positive(value: float, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (float, int)) or not isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be a finite positive number")
    return value


def shaft_power_from_torque_speed(torque_nm: float, speed_rpm: float) -> float:
    return positive(torque_nm, "torque_nm") * positive(speed_rpm, "speed_rpm") / 9550.0


def shaft_speed_from_power_torque(power_kw: float, torque_nm: float) -> float:
    return 9550.0 * positive(power_kw, "power_kw") / positive(torque_nm, "torque_nm")


def transmission_ratio(input_speed_rpm: float, output_speed_rpm: float) -> float:
    return positive(input_speed_rpm, "input_speed_rpm") / positive(output_speed_rpm, "output_speed_rpm")


def gear_ratio(pinion_teeth: int, gear_teeth: int) -> float:
    for value in (pinion_teeth, gear_teeth):
        if type(value) is not int or value <= 0:
            raise ValueError("tooth counts must be positive integers")
    return gear_teeth / pinion_teeth


def standard_spur_center_distance(module_mm: float, pinion_teeth: int, gear_teeth: int) -> float:
    gear_ratio(pinion_teeth, gear_teeth)  # validate integer tooth counts
    return positive(module_mm, "module_mm") * (pinion_teeth + gear_teeth) / 2.0
