"""Two-plane statics for a simply supported shaft with transverse point loads.

Model:
- Supports A and B are ideal simple supports at x=0 and x=L.
- Loads are concentrated transverse forces at specified axial positions.
- Positive y/z loads act along the positive corresponding axes.
- Reactions are returned with signed components.
- Bending moments are calculated independently in the y- and z-load planes.

The model supports transverse point loads (including overhung loads), uniform
distributed loads over finite intervals, and applied bending couples. It
excludes axial loads, torsion distribution, elastic deflection, stress
concentration and fatigue. Confirm the actual free-body diagram and sign
convention before use.
"""
from dataclasses import dataclass
from math import hypot, isfinite


@dataclass(frozen=True)
class TransversePointLoad:
    x_m: float
    force_y_n: float = 0.0
    force_z_n: float = 0.0


@dataclass(frozen=True)
class UniformDistributedLoad:
    start_x_m: float
    end_x_m: float
    force_y_n_per_m: float = 0.0
    force_z_n_per_m: float = 0.0


@dataclass(frozen=True)
class AppliedBendingCouple:
    x_m: float
    moment_y_nm: float = 0.0
    moment_z_nm: float = 0.0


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
    distributed_loads: tuple[UniformDistributedLoad, ...]
    applied_couples: tuple[AppliedBendingCouple, ...]
    reactions: SupportReactions

    @property
    def min_x_m(self) -> float:
        return min(0.0, *(load.x_m for load in self.loads),
                   *(load.start_x_m for load in self.distributed_loads),
                   *(couple.x_m for couple in self.applied_couples))

    @property
    def max_x_m(self) -> float:
        return max(self.span_m, *(load.x_m for load in self.loads),
                   *(load.end_x_m for load in self.distributed_loads),
                   *(couple.x_m for couple in self.applied_couples))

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
        for load in self.distributed_loads:
            end = min(x_m, load.end_x_m)
            length = max(0.0, end - load.start_x_m)
            if length > 0.0:
                shear_y += load.force_y_n_per_m * length
                shear_z += load.force_z_n_per_m * length
        return ShaftShear(x_m, shear_y, shear_z)

    def diagram_points(self) -> tuple[ShaftDiagramPoint, ...]:
        """Return left/right stations at each internal point-load discontinuity."""
        positions = sorted(set(
            [0.0, self.span_m]
            + [load.x_m for load in self.loads]
            + [x for load in self.distributed_loads
               for x in (load.start_x_m, load.end_x_m)]
            + [couple.x_m for couple in self.applied_couples]
        ))
        stations = []
        for position in positions:
            stations.extend(((position, "left"), (position, "right")))
        points = []
        for x_m, side in stations:
            shear = self.shear_at(x_m, side)
            moment = self.moment_at(x_m, side)
            points.append(ShaftDiagramPoint(
                x_m, side, shear.shear_y_n, shear.shear_z_n,
                moment.moment_y_nm, moment.moment_z_nm,
                moment.resultant_moment_nm
            ))
        return tuple(points)

    def moment_at(self, x_m: float, side: str = "right") -> ShaftMoment:
        """Return signed bending moments; side resolves applied-couple jumps."""
        if not isfinite(x_m) or not (self.min_x_m <= x_m <= self.max_x_m):
            raise ValueError("x_m must lie within the modeled shaft/load extent")
        if side not in ("left", "right"):
            raise ValueError("side must be 'left' or 'right'")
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
        for load in self.distributed_loads:
            end = min(x_m, load.end_x_m)
            if end > load.start_x_m:
                length = end - load.start_x_m
                arm = x_m - (load.start_x_m + end) / 2.0
                my += load.force_z_n_per_m * length * arm
                mz += load.force_y_n_per_m * length * arm
        for couple in self.applied_couples:
            include = couple.x_m < x_m or (side == "right" and couple.x_m == x_m)
            if include:
                my -= couple.moment_y_nm
                mz -= couple.moment_z_nm
        return ShaftMoment(x_m, my, mz, hypot(my, mz))


def _finite(name: str, value: float) -> None:
    if not isfinite(value):
        raise ValueError(f"{name} must be finite")


def calculate_simply_supported_shaft(
    span_m: float,
    loads: tuple[TransversePointLoad, ...] | list[TransversePointLoad] = (),
    distributed_loads: tuple[UniformDistributedLoad, ...] | list[UniformDistributedLoad] = (),
    applied_couples: tuple[AppliedBendingCouple, ...] | list[AppliedBendingCouple] = (),
) -> ShaftStaticsResult:
    """Calculate support reactions for transverse loads and bending couples."""
    _finite("span_m", span_m)
    if span_m <= 0:
        raise ValueError("span_m must be > 0")
    if not loads and not distributed_loads and not applied_couples:
        raise ValueError("at least one load or applied couple is required")

    normalized = tuple(loads)
    normalized_distributed = tuple(distributed_loads)
    normalized_couples = tuple(applied_couples)
    for index, load in enumerate(normalized, start=1):
        _finite(f"loads[{index}].x_m", load.x_m)
        _finite(f"loads[{index}].force_y_n", load.force_y_n)
        _finite(f"loads[{index}].force_z_n", load.force_z_n)
        # Loads may act on overhung shaft portions outside either support.
    for index, load in enumerate(normalized_distributed, start=1):
        _finite(f"distributed_loads[{index}].start_x_m", load.start_x_m)
        _finite(f"distributed_loads[{index}].end_x_m", load.end_x_m)
        _finite(f"distributed_loads[{index}].force_y_n_per_m", load.force_y_n_per_m)
        _finite(f"distributed_loads[{index}].force_z_n_per_m", load.force_z_n_per_m)
        if load.end_x_m <= load.start_x_m:
            raise ValueError(f"distributed_loads[{index}] must have end_x_m > start_x_m")
    for index, couple in enumerate(normalized_couples, start=1):
        _finite(f"applied_couples[{index}].x_m", couple.x_m)
        _finite(f"applied_couples[{index}].moment_y_nm", couple.moment_y_nm)
        _finite(f"applied_couples[{index}].moment_z_nm", couple.moment_z_nm)

    point_sum_y = sum(load.force_y_n for load in normalized)
    point_sum_z = sum(load.force_z_n for load in normalized)
    point_moment_y = sum(load.force_y_n * load.x_m for load in normalized)
    point_moment_z = sum(load.force_z_n * load.x_m for load in normalized)
    dist_sum_y = sum(load.force_y_n_per_m * (load.end_x_m - load.start_x_m)
                     for load in normalized_distributed)
    dist_sum_z = sum(load.force_z_n_per_m * (load.end_x_m - load.start_x_m)
                     for load in normalized_distributed)
    dist_moment_y = sum(load.force_y_n_per_m * (load.end_x_m**2 - load.start_x_m**2) / 2.0
                        for load in normalized_distributed)
    dist_moment_z = sum(load.force_z_n_per_m * (load.end_x_m**2 - load.start_x_m**2) / 2.0
                        for load in normalized_distributed)
    couple_sum_y = sum(c.moment_y_nm for c in normalized_couples)
    couple_sum_z = sum(c.moment_z_nm for c in normalized_couples)
    moment_y_about_a = point_moment_z + dist_moment_z + couple_sum_y
    moment_z_about_a = point_moment_y + dist_moment_y + couple_sum_z
    sum_y = point_sum_y + dist_sum_y
    sum_z = point_sum_z + dist_sum_z

    reaction_b_y = -moment_y_about_a / span_m
    reaction_a_y = -sum_y - reaction_b_y
    reaction_b_z = -moment_z_about_a / span_m
    reaction_a_z = -sum_z - reaction_b_z

    reactions = SupportReactions(
        reaction_a_y, reaction_b_y, reaction_a_z, reaction_b_z
    )
    return ShaftStaticsResult(
        span_m, normalized, normalized_distributed, normalized_couples, reactions
    )
