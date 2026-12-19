"""Machine-element calculations and statics models."""

from .gear_shaft_loads import GearShaftLoad, map_spur_gear_forces_to_shaft
from .shaft_strength import (
    SolidShaftNominalStress,
    calculate_solid_circular_shaft_nominal_stress,
)
from .shaft_torsion import AppliedShaftTorque, calculate_shaft_torque_distribution
from .shaft_statics import (
    AppliedBendingCouple,
    TransversePointLoad,
    UniformDistributedLoad,
    calculate_simply_supported_shaft,
)

__all__ = [
    "AppliedBendingCouple",
    "AppliedShaftTorque",
    "GearShaftLoad",
    "SolidShaftNominalStress",
    "TransversePointLoad",
    "UniformDistributedLoad",
    "calculate_shaft_torque_distribution",
    "calculate_simply_supported_shaft",
    "calculate_solid_circular_shaft_nominal_stress",
    "map_spur_gear_forces_to_shaft",
]
