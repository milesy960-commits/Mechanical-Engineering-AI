"""Drive baseline calculations for belt conveyors and reduction drives."""
from dataclasses import dataclass
from math import isfinite, pi


@dataclass(frozen=True)
class DriveRatioCandidate:
    total_ratio: float
    actual_working_speed_rpm: float
    target_working_speed_rpm: float
    speed_deviation_percent: float
    allowable_deviation_percent: float
    speed_tolerance_passes: bool


@dataclass(frozen=True)
class DriveEfficiencyBreakdown:
    belt_efficiency: float
    gear_efficiency_per_stage: float
    gear_stage_count: int
    bearing_efficiency_per_pair: float
    bearing_pair_count: int
    coupling_efficiency: float
    coupling_count: int
    transmission_efficiency: float


@dataclass(frozen=True)
class BeltConveyorOperatingPoint:
    useful_power_kw: float
    drum_speed_rpm: float
    useful_drum_torque_nm: float
    work_machine_efficiency: float
    required_drum_input_power_kw: float
    required_drum_input_torque_nm: float


def calculate_belt_conveyor_operating_point(
    traction_force_n: float,
    belt_speed_m_s: float,
    drum_diameter_mm: float,
    work_machine_efficiency: float,
) -> BeltConveyorOperatingPoint:
    """Calculate useful belt power, drum speed/torque and drum input power.

    P_useful = F*v
    n_drum = 60*v/(pi*D)
    T_useful = F*D/2
    P_drum_input = P_useful/eta_work
    T_drum_input = T_useful/eta_work

    F in N, v in m/s, D in mm, efficiency dimensionless.
    """
    values = {
        "traction_force_n": traction_force_n,
        "belt_speed_m_s": belt_speed_m_s,
        "drum_diameter_mm": drum_diameter_mm,
        "work_machine_efficiency": work_machine_efficiency,
    }
    for name, value in values.items():
        if not isfinite(value) or value <= 0:
            raise ValueError(f"{name} must be finite and > 0")
    if work_machine_efficiency > 1:
        raise ValueError("work_machine_efficiency must be <= 1")
    diameter_m = drum_diameter_mm / 1000.0
    useful_power_kw = traction_force_n * belt_speed_m_s / 1000.0
    drum_speed_rpm = 60.0 * belt_speed_m_s / (pi * diameter_m)
    useful_torque_nm = traction_force_n * diameter_m / 2.0
    input_power_kw = useful_power_kw / work_machine_efficiency
    input_torque_nm = useful_torque_nm / work_machine_efficiency
    return BeltConveyorOperatingPoint(
        useful_power_kw, drum_speed_rpm, useful_torque_nm,
        work_machine_efficiency, input_power_kw, input_torque_nm
    )


def calculate_required_motor_power(
    useful_work_power_kw: float,
    work_machine_efficiency: float,
    transmission_efficiency: float,
) -> float:
    """Calculate motor input power Pm=Puseful/(eta_work*eta_transmission)."""
    for name, value in (
        ("useful_work_power_kw", useful_work_power_kw),
        ("work_machine_efficiency", work_machine_efficiency),
        ("transmission_efficiency", transmission_efficiency),
    ):
        if not isfinite(value) or value <= 0:
            raise ValueError(f"{name} must be finite and > 0")
    if work_machine_efficiency > 1 or transmission_efficiency > 1:
        raise ValueError("efficiencies must be <= 1")
    return useful_work_power_kw / (
        work_machine_efficiency * transmission_efficiency
    )


def calculate_total_transmission_ratio(
    motor_speed_rpm: float,
    working_shaft_speed_rpm: float,
) -> float:
    """Calculate total reduction ratio i_total=n_motor/n_working."""
    if not isfinite(motor_speed_rpm) or motor_speed_rpm <= 0:
        raise ValueError("motor_speed_rpm must be finite and > 0")
    if not isfinite(working_shaft_speed_rpm) or working_shaft_speed_rpm <= 0:
        raise ValueError("working_shaft_speed_rpm must be finite and > 0")
    return motor_speed_rpm / working_shaft_speed_rpm


def calculate_transmission_efficiency(
    belt_efficiency: float,
    gear_efficiency_per_stage: float,
    gear_stage_count: int,
    bearing_efficiency_per_pair: float,
    bearing_pair_count: int,
    coupling_efficiency: float,
    coupling_count: int,
) -> DriveEfficiencyBreakdown:
    """Multiply component efficiencies without including work-machine efficiency."""
    efficiencies = {
        "belt_efficiency": belt_efficiency,
        "gear_efficiency_per_stage": gear_efficiency_per_stage,
        "bearing_efficiency_per_pair": bearing_efficiency_per_pair,
        "coupling_efficiency": coupling_efficiency,
    }
    for name, value in efficiencies.items():
        if not isfinite(value) or value <= 0 or value > 1:
            raise ValueError(f"{name} must be finite and within (0, 1]")
    counts = {
        "gear_stage_count": gear_stage_count,
        "bearing_pair_count": bearing_pair_count,
        "coupling_count": coupling_count,
    }
    for name, value in counts.items():
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            raise ValueError(f"{name} must be a non-negative integer")
    total = (
        belt_efficiency
        * gear_efficiency_per_stage ** gear_stage_count
        * bearing_efficiency_per_pair ** bearing_pair_count
        * coupling_efficiency ** coupling_count
    )
    return DriveEfficiencyBreakdown(
        belt_efficiency, gear_efficiency_per_stage, gear_stage_count,
        bearing_efficiency_per_pair, bearing_pair_count,
        coupling_efficiency, coupling_count, total
    )


def evaluate_drive_ratio_candidate(
    motor_speed_rpm: float,
    target_working_speed_rpm: float,
    belt_ratio: float,
    first_gear_ratio: float,
    second_gear_ratio: float,
    allowable_speed_deviation_percent: float,
) -> DriveRatioCandidate:
    """Evaluate motor/belt/two-stage gear ratios against target working speed."""
    values = {
        "motor_speed_rpm": motor_speed_rpm,
        "target_working_speed_rpm": target_working_speed_rpm,
        "belt_ratio": belt_ratio,
        "first_gear_ratio": first_gear_ratio,
        "second_gear_ratio": second_gear_ratio,
        "allowable_speed_deviation_percent": allowable_speed_deviation_percent,
    }
    for name, value in values.items():
        if not isfinite(value) or value <= 0:
            raise ValueError(f"{name} must be finite and > 0")
    total_ratio = belt_ratio * first_gear_ratio * second_gear_ratio
    actual_speed = motor_speed_rpm / total_ratio
    deviation = (actual_speed - target_working_speed_rpm) / target_working_speed_rpm * 100.0
    passes = abs(deviation) <= allowable_speed_deviation_percent
    return DriveRatioCandidate(
        total_ratio, actual_speed, target_working_speed_rpm,
        deviation, allowable_speed_deviation_percent, passes
    )
