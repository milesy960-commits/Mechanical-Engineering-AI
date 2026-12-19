"""Piecewise-constant stepped-shaft geometry for local section sizing.

Segments are contiguous axial intervals with a constant solid-round diameter.
Shoulder stress concentration is deliberately not inferred from diameter steps;
it requires separately verified fillet/keyway geometry and source-backed factors.
"""
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class ShaftGeometrySegment:
    start_x_m: float
    end_x_m: float
    diameter_m: float


@dataclass(frozen=True)
class SteppedShaftGeometry:
    segments: tuple[ShaftGeometrySegment, ...]

    @property
    def length_m(self) -> float:
        return self.segments[-1].end_x_m

    def diameter_at(self, x_m: float, side: str = "right") -> float:
        if not isfinite(x_m) or not (0.0 <= x_m <= self.length_m):
            raise ValueError("x_m must lie within the shaft geometry")
        if side not in ("left", "right"):
            raise ValueError("side must be 'left' or 'right'")
        if side == "right":
            for index, segment in enumerate(self.segments):
                is_last = index == len(self.segments) - 1
                if segment.start_x_m <= x_m < segment.end_x_m:
                    return segment.diameter_m
                if is_last and x_m == segment.end_x_m:
                    return segment.diameter_m
        else:
            for index, segment in enumerate(self.segments):
                is_first = index == 0
                if segment.start_x_m < x_m <= segment.end_x_m:
                    return segment.diameter_m
                if is_first and x_m == segment.start_x_m:
                    return segment.diameter_m
        raise ValueError("no shaft segment found at x_m")


def create_stepped_shaft_geometry(
    segments: tuple[ShaftGeometrySegment, ...] | list[ShaftGeometrySegment],
    continuity_tolerance_m: float = 1e-9,
) -> SteppedShaftGeometry:
    """Validate and create contiguous, positive-diameter shaft segments."""
    normalized = tuple(segments)
    if not normalized:
        raise ValueError("at least one shaft geometry segment is required")
    if not isfinite(continuity_tolerance_m) or continuity_tolerance_m < 0:
        raise ValueError("continuity_tolerance_m must be finite and >= 0")
    for index, segment in enumerate(normalized, start=1):
        for name, value in (
            ("start_x_m", segment.start_x_m),
            ("end_x_m", segment.end_x_m),
            ("diameter_m", segment.diameter_m),
        ):
            if not isfinite(value):
                raise ValueError(f"segments[{index}].{name} must be finite")
        if segment.start_x_m < 0 or segment.end_x_m <= segment.start_x_m:
            raise ValueError(f"segments[{index}] must have 0 <= start < end")
        if segment.diameter_m <= 0:
            raise ValueError(f"segments[{index}].diameter_m must be > 0")
        if index == 1 and abs(segment.start_x_m) > continuity_tolerance_m:
            raise ValueError("first shaft segment must start at x=0")
        if index > 1:
            previous = normalized[index - 2]
            gap = segment.start_x_m - previous.end_x_m
            if abs(gap) > continuity_tolerance_m:
                raise ValueError("shaft segments must be contiguous and non-overlapping")
    return SteppedShaftGeometry(normalized)
