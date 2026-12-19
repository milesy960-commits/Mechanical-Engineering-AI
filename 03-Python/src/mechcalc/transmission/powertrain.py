"""Unit-explicit preliminary powertrain calculations.

Source/provenance map:
- Work-machine power: BK-CD6-2-2 (force/linear-speed form; verify task force meaning).
- Power/torque relation: BK-CD6-2-3 (torque/speed/power relation).
- Two-stage expanded reducer split: BK-CD6-2-8.
- Stage efficiency product and total ratio: BK-CD6-2-4, BK-CD6-2-6 and BK-CD6-2-7.

All functions use named engineering units in argument and result names.
The conventional relation T[N·m] = 9550*P[kW]/n[r/min] is used.
This is a calculation aid, not a substitute for source review or design approval.
"""
from dataclasses import dataclass
from math import isfinite, pi, sqrt


@dataclass(frozen=True)
class WorkMachineState:
    useful_power_kw: float
    working_speed_rpm: float
    useful_torque_nm: float


@dataclass(frozen=True)
class ShaftState:
    power_kw: float
    speed_rpm: float
    torque_nm: float


@dataclass(frozen=True)
class StageResult:
    input_state: ShaftState
    output_state: ShaftState
    ratio: float
    efficiency: float

    @property
    def power_loss_kw(self) -> float:
        return self.input_state.power_kw - self.output_state.power_kw


@dataclass(frozen=True)
class TransmissionChainResult:
    initial_state: ShaftState
    shaft_states: tuple[ShaftState, ...]
    stage_results: tuple[StageResult, ...]
    total_ratio: float
    total_efficiency: float

    @property
    def total_power_loss_kw(self) -> float:
        return self.initial_state.power_kw - self.shaft_states[-1].power_kw


@dataclass(frozen=True)
class TwoStageRatio:
    total_ratio: float
    high_speed_ratio: float
    low_speed_ratio: float
    high_stage_factor: float


def _positive(name: str, value: float) -> None:
    if not isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be finite and > 0")


def calculate_work_machine(
    tangential_force_n: float,
    linear_speed_m_s: float,
    drum_diameter_m: float,
) -> WorkMachineState:
    """Calculate useful power, drum speed and useful torque.

    Assumptions: force is the effective tangential load at the drum and
    linear_speed is the drum circumferential speed. No efficiency is included.
    """
    _positive("tangential_force_n", tangential_force_n)
    _positive("linear_speed_m_s", linear_speed_m_s)
    _positive("drum_diameter_m", drum_diameter_m)
    power_kw = tangential_force_n * linear_speed_m_s / 1000.0
    speed_rpm = 60.0 * linear_speed_m_s / (pi * drum_diameter_m)
    torque_nm = tangential_force_n * drum_diameter_m / 2.0
    return WorkMachineState(power_kw, speed_rpm, torque_nm)


def shaft_state_from_power_speed(power_kw: float, speed_rpm: float) -> ShaftState:
    """Derive shaft torque from power and rotational speed."""
    _positive("power_kw", power_kw)
    _positive("speed_rpm", speed_rpm)
    return ShaftState(power_kw, speed_rpm, 9550.0 * power_kw / speed_rpm)


def transmit_through_stage(
    input_state: ShaftState,
    ratio: float,
    efficiency: float,
) -> StageResult:
    """Calculate output shaft state for a reduction stage.

    ratio = input speed / output speed; efficiency is the power efficiency
    of this stage only. Bearing losses must not be counted twice.
    """
    _positive("ratio", ratio)
    if not isfinite(efficiency) or not (0.0 < efficiency <= 1.0):
        raise ValueError("efficiency must be finite and satisfy 0 < efficiency <= 1")
    _positive("input_state.power_kw", input_state.power_kw)
    _positive("input_state.speed_rpm", input_state.speed_rpm)
    output_power = input_state.power_kw * efficiency
    output_speed = input_state.speed_rpm / ratio
    output_state = shaft_state_from_power_speed(output_power, output_speed)
    return StageResult(input_state, output_state, ratio, efficiency)



def calculate_transmission_chain(
    input_state: ShaftState,
    stage_specs: tuple[tuple[float, float], ...] | list[tuple[float, float]],
) -> TransmissionChainResult:
    """Calculate sequential shaft states for a chain of reduction stages.

    Each stage specification is (ratio, efficiency). The returned shaft_states
    includes the input shaft followed by each stage output shaft. Efficiency is
    applied once per stage; do not also apply a separate aggregate efficiency.
    """
    if not stage_specs:
        raise ValueError("stage_specs must contain at least one stage")
    _positive("input_state.power_kw", input_state.power_kw)
    _positive("input_state.speed_rpm", input_state.speed_rpm)
    states = [input_state]
    results = []
    current = input_state
    total_ratio = 1.0
    total_efficiency = 1.0
    for index, (ratio, efficiency) in enumerate(stage_specs, start=1):
        try:
            stage = transmit_through_stage(current, ratio, efficiency)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"invalid stage {index}: {exc}") from exc
        results.append(stage)
        current = stage.output_state
        states.append(current)
        total_ratio *= ratio
        total_efficiency *= efficiency
    return TransmissionChainResult(
        initial_state=input_state,
        shaft_states=tuple(states),
        stage_results=tuple(results),
        total_ratio=total_ratio,
        total_efficiency=total_efficiency,
    )


def split_two_stage_expanded_ratio(
    total_ratio: float,
    high_stage_factor: float = 1.35,
) -> TwoStageRatio:
    """Apply the textbook reference split for a two-stage expanded reducer.

    i1 = sqrt(k * i_total), i2 = i_total / i1.
    The factor k is a reference interval (typically 1.3–1.4 in the cited
    course-design text), not an unconditional optimum. Structural layout,
    gear diameters, immersion/lubrication and strength must be reviewed.
    """
    _positive("total_ratio", total_ratio)
    if not isfinite(high_stage_factor) or not (1.3 <= high_stage_factor <= 1.4):
        raise ValueError("high_stage_factor must be within the cited 1.3–1.4 interval")
    high_ratio = sqrt(high_stage_factor * total_ratio)
    low_ratio = total_ratio / high_ratio
    if high_ratio <= 1.0 or low_ratio <= 1.0:
        raise ValueError("total_ratio is too small for two reduction stages under this split")
    return TwoStageRatio(total_ratio, high_ratio, low_ratio, high_stage_factor)
