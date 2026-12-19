"""Machine-element calculations and statics models."""

from .gear_shaft_loads import GearShaftLoad, map_spur_gear_forces_to_shaft
from .shaft_statics import (
    AppliedBendingCouple,
    TransversePointLoad,
    UniformDistributedLoad,
    calculate_simply_supported_shaft,
)

__all__ = [
    "AppliedBendingCouple",
    "GearShaftLoad",
    "TransversePointLoad",
    "UniformDistributedLoad",
    "calculate_simply_supported_shaft",
    "map_spur_gear_forces_to_shaft",
]
