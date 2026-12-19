"""Piecewise-constant shaft torque distribution from discrete applied torques.

Convention: Applied torques are signed external torques about the +x shaft axis.
For a cut, internal torque is the negative algebraic sum of external torques
to the left of the cut. The supplied applied torques must balance globally.
This ideal 1-D model does not infer gear rotation, torque direction or losses.
"""
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class AppliedShaftTorque:
    x_m: float
    torque_nm: float


@dataclass(frozen=True)
class ShaftTorqueStation:
    x_m: float
    side: str
    internal_torque_nm: float


@dataclass(frozen=True)
class ShaftTorqueDistribution:
    length_m: float
    applied_torques: tuple[AppliedShaftTorque, ...]

    def torque_at(self, x_m: float, side: str = "right") -> float:
        if not isfinite(x_m) or not (0.0 <= x_m <= self.length_m):
            raise ValueError("x_m must lie within [0, length_m]")
        if side not in ("left", "right"):
            raise ValueError("side must be 'left' or 'right'")
        external_left = sum(
            item.torque_nm
            for item in self.applied_torques
            if item.x_m < x_m or (side == "right" and item.x_m == x_m)
        )
        return -external_left

    def diagram_points(self) -> tuple[ShaftTorqueStation, ...]:
        positions = sorted({0.0, self.length_m, *(t.x_m for t in self.applied_torques)})
        return tuple(
            ShaftTorqueStation(x, side, self.torque_at(x, side))
            for x in positions
            for side in ("left", "right")
        )


def calculate_shaft_torque_distribution(
    length_m: float,
    applied_torques: tuple[AppliedShaftTorque, ...] | list[AppliedShaftTorque],
    equilibrium_relative_tolerance: float = 1e-9,
) -> ShaftTorqueDistribution:
    """Build a balanced, piecewise-constant internal torque diagram."""
    if not isfinite(length_m) or length_m <= 0:
        raise ValueError("length_m must be finite and > 0")
    if not isfinite(equilibrium_relative_tolerance) or equilibrium_relative_tolerance <= 0:
        raise ValueError("equilibrium_relative_tolerance must be finite and > 0")
    torques = tuple(applied_torques)
    if not torques:
        raise ValueError("at least one applied torque is required")
    for index, item in enumerate(torques, start=1):
        if not isfinite(item.x_m) or not (0.0 <= item.x_m <= length_m):
            raise ValueError(f"applied_torques[{index}].x_m must lie within the shaft")
        if not isfinite(item.torque_nm):
            raise ValueError(f"applied_torques[{index}].torque_nm must be finite")
    net = sum(item.torque_nm for item in torques)
    scale = max(1.0, sum(abs(item.torque_nm) for item in torques))
    if abs(net) > equilibrium_relative_tolerance * scale:
        raise ValueError(
            f"applied torques are not in equilibrium: algebraic sum={net:.12g} N*m"
        )
    return ShaftTorqueDistribution(length_m, torques)
