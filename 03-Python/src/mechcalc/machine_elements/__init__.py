"""Machine-element calculations and statics models."""

from .gear_shaft_loads import GearShaftLoad, map_spur_gear_forces_to_shaft
from .shaft_analysis import (
    ShaftSectionAnalysis,
    analyze_solid_shaft_section,
    analyze_stepped_shaft_section,
)
from .shaft_geometry import (
    ShaftGeometrySegment,
    SteppedShaftGeometry,
    create_stepped_shaft_geometry,
)
from .shaft_materials import ShaftAllowableStress, select_shaft_allowable_bending_stress
from .shaft_strength import (
    SolidShaftNominalStress,
    TextbookShaftStrengthCheck,
    TextbookShaftEquivalentStress,
    TorqueLoadCase,
    calculate_solid_circular_shaft_nominal_stress,
    calculate_textbook_shaft_equivalent_stress,
    evaluate_textbook_shaft_bending_strength,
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
    "ShaftGeometrySegment",
    "ShaftSectionAnalysis",
    "ShaftAllowableStress",
    "SolidShaftNominalStress",
    "SteppedShaftGeometry",
    "TextbookShaftEquivalentStress",
    "TextbookShaftStrengthCheck",
    "TorqueLoadCase",
    "TransversePointLoad",
    "UniformDistributedLoad",
    "analyze_solid_shaft_section",
    "analyze_stepped_shaft_section",
    "calculate_shaft_torque_distribution",
    "calculate_simply_supported_shaft",
    "calculate_solid_circular_shaft_nominal_stress",
    "calculate_textbook_shaft_equivalent_stress",
    "create_stepped_shaft_geometry",
    "evaluate_textbook_shaft_bending_strength",
    "select_shaft_allowable_bending_stress",
    "map_spur_gear_forces_to_shaft",
]
