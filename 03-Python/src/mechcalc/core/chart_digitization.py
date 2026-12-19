"""Calibrate pixel coordinates from scanned engineering charts.

This module converts manually or image-processed pixel picks to chart values.
It does not identify curves, infer material groups, or certify the source read.
Keep source image, printed/PDF page, calibration anchors, line-width estimate,
and verification status alongside every engineering dataset.
"""
from dataclasses import dataclass
from math import isfinite, log10, pow


@dataclass(frozen=True)
class AxisCalibration:
    """Two-point axis calibration; pixel coordinates may increase or decrease.

    pixel_start maps to value_start and pixel_end maps to value_end.
    For logarithmic axes, both values must be strictly positive. Extrapolation
    is rejected by default and must be explicitly opted into by the caller.
    """

    pixel_start: float
    pixel_end: float
    value_start: float
    value_end: float
    scale: str = "linear"

    def __post_init__(self) -> None:
        values = (
            self.pixel_start,
            self.pixel_end,
            self.value_start,
            self.value_end,
        )
        if not all(isfinite(value) for value in values):
            raise ValueError("axis calibration values must be finite")
        if self.pixel_start == self.pixel_end:
            raise ValueError("axis pixel anchors must be distinct")
        if self.value_start == self.value_end:
            raise ValueError("axis value anchors must be distinct")
        if self.scale not in ("linear", "log10"):
            raise ValueError("scale must be 'linear' or 'log10'")
        if self.scale == "log10" and min(self.value_start, self.value_end) <= 0:
            raise ValueError("log10 axis anchors must be positive")

    def pixel_to_value(
        self, pixel: float, allow_extrapolation: bool = False
    ) -> float:
        if not isfinite(pixel):
            raise ValueError("pixel coordinate must be finite")
        if not allow_extrapolation and not min(self.pixel_start, self.pixel_end) <= pixel <= max(self.pixel_start, self.pixel_end):
            raise ValueError("pixel coordinate is outside calibrated axis; extrapolation is disabled")
        fraction = (pixel - self.pixel_start) / (
            self.pixel_end - self.pixel_start
        )
        if self.scale == "linear":
            return self.value_start + fraction * (
                self.value_end - self.value_start
            )
        start_log = log10(self.value_start)
        end_log = log10(self.value_end)
        return pow(10.0, start_log + fraction * (end_log - start_log))

    def value_to_pixel(
        self, value: float, allow_extrapolation: bool = False
    ) -> float:
        if not isfinite(value):
            raise ValueError("axis value must be finite")
        if self.scale == "log10" and value <= 0:
            raise ValueError("log10 axis values must be positive")
        if not allow_extrapolation and not min(self.value_start, self.value_end) <= value <= max(self.value_start, self.value_end):
            raise ValueError("axis value is outside calibrated range; extrapolation is disabled")
        if self.scale == "log10":
            value_position = log10(value)
            start_position = log10(self.value_start)
            end_position = log10(self.value_end)
        else:
            value_position = value
            start_position = self.value_start
            end_position = self.value_end
        fraction = (value_position - start_position) / (
            end_position - start_position
        )
        return self.pixel_start + fraction * (
            self.pixel_end - self.pixel_start
        )

    def value_uncertainty_from_pixels(
        self, pixel: float, half_width_px: float
    ) -> float:
        """Return conservative local value uncertainty from a pixel half-width."""
        if not isfinite(half_width_px) or half_width_px < 0:
            raise ValueError("half_width_px must be finite and >= 0")
        if (
            pixel - half_width_px < min(self.pixel_start, self.pixel_end)
            or pixel + half_width_px > max(self.pixel_start, self.pixel_end)
        ):
            raise ValueError("pixel uncertainty interval exceeds calibrated axis")
        center = self.pixel_to_value(pixel)
        lower = self.pixel_to_value(pixel - half_width_px)
        upper = self.pixel_to_value(pixel + half_width_px)
        return max(abs(center - lower), abs(upper - center))


@dataclass(frozen=True)
class DigitizedChartPoint:
    pixel_x: float
    pixel_y: float
    x_value: float
    y_value: float
    x_uncertainty: float
    y_uncertainty: float


def digitize_pixel_points(
    pixel_points: tuple[tuple[float, float], ...],
    x_axis: AxisCalibration,
    y_axis: AxisCalibration,
    pixel_half_width: float = 1.0,
) -> tuple[DigitizedChartPoint, ...]:
    """Convert a sequence of (x_pixel, y_pixel) picks with local error bounds."""
    if not isfinite(pixel_half_width) or pixel_half_width < 0:
        raise ValueError("pixel_half_width must be finite and >= 0")
    result = []
    for pixel_x, pixel_y in pixel_points:
        x_value = x_axis.pixel_to_value(pixel_x)
        y_value = y_axis.pixel_to_value(pixel_y)
        result.append(
            DigitizedChartPoint(
                pixel_x=pixel_x,
                pixel_y=pixel_y,
                x_value=x_value,
                y_value=y_value,
                x_uncertainty=x_axis.value_uncertainty_from_pixels(
                    pixel_x, pixel_half_width
                ),
                y_uncertainty=y_axis.value_uncertainty_from_pixels(
                    pixel_y, pixel_half_width
                ),
            )
        )
    return tuple(result)
