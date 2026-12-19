"""Two-plane statics for a simply supported shaft with transverse point loads.

Model:
- Supports A and B are ideal simple supports at x=0 and x=L.
- Loads are concentrated transverse forces at specified axial positions.
- Positive y/z loads act along the positive corresponding axes.
- Reactions are returned with signed components.
- Bending moments are calculated independently in the y- and z-load planes.

This model excludes distributed loads, applied couples, overhung loads outside
the supports, elastic deflection, stress concentration and fatigue. Do not use
it until the actual shaft free-body diagram and coordinate/sign convention
have been checked.
"""
from dataclasses import dataclass
from math import hypot, isfinite


@dataclass(frozen=True)
class TransversePointLoad:
    x_m: float
    force_y_n: float = 0.0
    force_z_n: float = 0.0


@dataclass(frozen=True)
class SupportReactions:
    reaction_a_y_n: float
    reaction_b_y_n: float
    reaction_a_z_n: float
    reaction_b_z_n: float


@dataclass(frozen=True)
class ShaftMoment:
    x_m: float
    moment_y_nm: float
    moment_z_nm: float
    resultant_moment_nm: float


@dataclass(frozen=True)
class ShaftShear:
    x_m: float
    shear_y_n: float
    shear_z_n: float


@dataclass(frozen=True)
class ShaftDiagramPoint:
    x_m: float
    side: str
    shear_y_n: float
    shear_z_n: float
    moment_y_nm: float
    moment_z_nm: float
    resultant_moment_nm: float


@dataclass(frozen=True)
class ShaftStaticsResult:
    span_m: float
    loads: tuple[TransversePointLoad, ...]
    reactions: SupportReactions

    @property
    def min_x_m(self) -> float:
        return min(0.0, *(load.x_m for load in self.loads))

    @property
    def max_x_m(self) -> float:
        return max(self.span_m, *(load.x_m for load in self.loads))

    def shear_at(self, x_m: float, side: str = "right") -> ShaftShear:
        """Return signed internal shear; side selects the value at a load jump."""
        if not isfinite(x_m) or not (self.min_x_m <= x_m <= self.max_x_m):
            raise ValueError("x_m must lie within the modeled shaft/load extent")
        if side not in ("left", "right"):
            raise ValueError("side must be 'left' or 'right'")
        include_a = x_m > 0.0 or (side == "right" and x_m == 0.0)
        include_b = x_m > self.span_m or (side == "right" and x_m == self.span_m)
        shear_y = self.reactions.reaction_a_y_n if include_a else 0.0
        shear_z = self.reactions.reaction_a_z_n if include_a else 0.0
        if include_b:
            shear_y += self.reactions.reaction_b_y_n
            shear_z += self.reactions.reaction_b_z_n
        for load in self.loads:
            include = load.x_m < x_m or (side == "right" and load.x_m == x_m)
            if include:
                shear_y += load.force_y_n
                shear_z += load.force_z_n
        return ShaftShear(x_m, shear_y, shear_z)

    def diagram_points(self) -> tuple[ShaftDiagramPoint, ...]:
        """Return left/right stations at each internal point-load discontinuity."""
        positions = sorted(set(
            [0.0, self.span_m] + [load.x_m for load in self.loads]
        ))
        stations = []
        for position in positions:
            stations.extend(((position, "left"), (position, "right")))
        points = []
        for x_m, side in stations:
            shear = self.shear_at(x_m, side)
            moment = self.moment_at(x_m)
            points.append(ShaftDiagramPoint(
                x_m, side, shear.shear_y_n, shear.shear_z_n,
                moment.moment_y_nm, moment.moment_z_nm,
                moment.resultant_moment_nm
            ))
        return tuple(points)

    def moment_at(self, x_m: float) -> ShaftMoment:
        """Return signed bending moments at section x_m."""
        if not isfinite(x_m) or not (self.min_x_m <= x_m <= self.max_x_m):
            raise ValueError("x_m must lie within the modeled shaft/load extent")
        my = 0.0
        mz = 0.0
        if x_m >= 0.0:
            my += self.reactions.reaction_a_z_n * x_m
            mz += self.reactions.reaction_a_y_n * x_m
        if x_m >= self.span_m:
            my += self.reactions.reaction_b_z_n * (x_m - self.span_m)
            mz += self.reactions.reaction_b_y_n * (x_m - self.span_m)
        for load in self.loads:
            if load.x_m <= x_m:
                my += load.force_z_n * (x_m - load.x_m)
                mz += load.force_y_n * (x_m - load.x_m)
        return ShaftMoment(x_m, my, mz, hypot(my, mz))


def _finite(name: str, value: float) -> None:
    if not isfinite(value):
        raise ValueError(f"{name} must be finite")


def calculate_simply_supported_shaft(
    span_m: float,
    loads: tuple[TransversePointLoad, ...] | list[TransversePointLoad],
) -> ShaftStaticsResult:
    """Calculate support reactions for point loads between two supports."""
    _finite("span_m", span_m)
    if span_m <= 0:
        raise ValueError("span_m must be > 0")
    if not loads:
        raise ValueError("at least one transverse point load is required")

    normalized = tuple(loads)
    for index, load in enumerate(normalized, start=1):
        _finite(f"loads[{index}].x_m", load.x_m)
        _finite(f"loads[{index}].force_y_n", load.force_y_n)
        _finite(f"loads[{index}].force_z_n", load.force_z_n)
        # Loads may act on overhung shaft portions outside either support.

    sum_y = sum(load.force_y_n for load in normalized)
    sum_z = sum(load.force_z_n for load in normalized)
    moment_y_about_a = sum(load.force_y_n * load.x_m for load in normalized)
    moment_z_about_a = sum(load.force_z_n * load.x_m for load in normalized)

    reaction_b_y = -moment_y_about_a / span_m
    reaction_a_y = -sum_y - reaction_b_y
    reaction_b_z = -moment_z_about_a / span_m
    reaction_a_z = -sum_z - reaction_b_z

    reactions = SupportReactions(
        reaction_a_y, reaction_b_y, reaction_a_z, reaction_b_z
    )
    return ShaftStaticsResult(span_m, normalized, reactions)
