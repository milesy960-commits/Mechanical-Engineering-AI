"""Preliminary drive calculations for the A6 two-stage spur-gear reducer project.

All inputs use explicit engineering units. This module intentionally stops before
motor selection and gear sizing because total transmission efficiency, service
conditions, motor data, and gear design factors must be sourced and reviewed first.
"""
from dataclasses import dataclass
from math import pi


@dataclass(frozen=True)
class WorkMachineResult:
    useful_power_kw: float
    drum_speed_rpm: float
    useful_drum_torque_nm: float
    required_shaft_power_kw: float | None
    required_shaft_torque_nm: float | None


def calculate_work_machine(
    force_kn: float,
    belt_speed_m_s: float,
    drum_diameter_mm: float,
    work_machine_efficiency: float | None = None,
) -> WorkMachineResult:
    """Calculate useful load power, drum speed and useful drum torque.

    If work_machine_efficiency is supplied (0 < eta <= 1), also calculate
    the required power and torque at the work-machine input shaft:
        P_shaft = F*v/(1000*eta)
        T_shaft = F*D/(2*eta)

    The force must represent the effective tangential working force and the
    speed must represent the drum/belt linear speed. Confirm both definitions
    against the original assignment before using the result in the final report.
    """
    if force_kn <= 0:
        raise ValueError("force_kn must be > 0")
    if belt_speed_m_s <= 0:
        raise ValueError("belt_speed_m_s must be > 0")
    if drum_diameter_mm <= 0:
        raise ValueError("drum_diameter_mm must be > 0")
    if work_machine_efficiency is not None and not (0 < work_machine_efficiency <= 1):
        raise ValueError("work_machine_efficiency must satisfy 0 < eta <= 1")

    force_n = force_kn * 1000.0
    diameter_m = drum_diameter_mm / 1000.0

    useful_power_kw = force_n * belt_speed_m_s / 1000.0
    drum_speed_rpm = 60.0 * belt_speed_m_s / (pi * diameter_m)
    useful_drum_torque_nm = force_n * diameter_m / 2.0

    if work_machine_efficiency is None:
        shaft_power = None
        shaft_torque = None
    else:
        shaft_power = useful_power_kw / work_machine_efficiency
        shaft_torque = useful_drum_torque_nm / work_machine_efficiency

    return WorkMachineResult(
        useful_power_kw=useful_power_kw,
        drum_speed_rpm=drum_speed_rpm,
        useful_drum_torque_nm=useful_drum_torque_nm,
        required_shaft_power_kw=shaft_power,
        required_shaft_torque_nm=shaft_torque,
    )


if __name__ == "__main__":
    result = calculate_work_machine(1.5, 2.3, 270.0)
    print(f"Useful load power: {result.useful_power_kw:.3f} kW")
    print(f"Drum speed: {result.drum_speed_rpm:.2f} r/min")
    print(f"Useful drum torque: {result.useful_drum_torque_nm:.2f} N·m")
    print("Shaft power/torque not calculated: work-machine efficiency not supplied.")
