"""Bounded, explicitly approximate KV lookup from textbook Figure 10-8."""

from dataclasses import dataclass
from math import isfinite
from bisect import bisect_left

from .gear_figure_10_8_kv_data import FIGURE_10_8_KV_SAMPLES


@dataclass(frozen=True)
class SpurGearDynamicFactorEstimate:
    curve_C: int
    pitch_line_velocity_m_s: float
    dynamic_factor_KV: float
    interpolation: str
    source_id: str = "BK-MD11-1to4"
    figure_id: str = "图10-8"
    printed_page: int = 207
    pdf_page: int = 210
    verification_status: str = "second_pass_visual_approximate"
    is_estimate: bool = True
    release_eligible: bool = False
    notes: str = (
        "Second-pass visual read from the source chart; approximate only. "
        "Do not use as an automatic design-release value."
    )


def select_spur_gear_dynamic_factor_estimate(
    curve_C: int,
    pitch_line_velocity_m_s: float,
) -> SpurGearDynamicFactorEstimate:
    """Interpolate an approximate KV from Fig.10-8 without extrapolation.

    The caller must explicitly choose the chart curve C. C is the textbook
    gear-transmission precision coefficient, not a precision-grade number
    to be guessed or copied blindly. For straight spur gears, the textbook
    directs the designer to use the stated medium-level precision curve and
    the pitch-line velocity at the face-width midpoint.

    This interface is intentionally non-release: all source values are
    approximate visual chart reads and the result always has release_eligible
    False. It rejects speeds outside the sampled range and never extrapolates.
    """
    if not isinstance(curve_C, int) or isinstance(curve_C, bool):
        raise ValueError("curve_C must be an explicit integer chart curve")
    if curve_C not in FIGURE_10_8_KV_SAMPLES:
        raise ValueError("curve_C must be one of the digitized Fig.10-8 curves: 6 to 12")
    if not isfinite(pitch_line_velocity_m_s) or pitch_line_velocity_m_s < 0:
        raise ValueError("pitch_line_velocity_m_s must be finite and >= 0")

    points = FIGURE_10_8_KV_SAMPLES[curve_C]
    speeds = [point[0] for point in points]
    velocity = float(pitch_line_velocity_m_s)
    if velocity < speeds[0] or velocity > speeds[-1]:
        raise ValueError(
            f"velocity outside sampled Fig.10-8 range for C={curve_C}: "
            f"{speeds[0]} to {speeds[-1]} m/s; extrapolation is prohibited"
        )

    index = bisect_left(speeds, velocity)
    if index < len(speeds) and abs(speeds[index] - velocity) <= 1e-12:
        value = points[index][1]
        interpolation = "exact_approximate_chart_sample"
    else:
        left_v, left_kv = points[index - 1]
        right_v, right_kv = points[index]
        ratio = (velocity - left_v) / (right_v - left_v)
        value = left_kv + ratio * (right_kv - left_kv)
        interpolation = "linear_interpolation_between_approximate_chart_samples"

    return SpurGearDynamicFactorEstimate(
        curve_C=curve_C,
        pitch_line_velocity_m_s=velocity,
        dynamic_factor_KV=value,
        interpolation=interpolation,
    )
