"""Machine-element calculations and statics models."""

from .gear_shaft_loads import GearShaftLoad, map_spur_gear_forces_to_shaft
from .shaft_analysis import (
    ShaftSectionAnalysis,
    analyze_solid_shaft_section,
    analyze_stepped_shaft_section,
)
from .shaft_fatigue import (\n    ShaftFatigueSafetyCheck,\n    TableBackedShaftFatigueCheck,\n    calculate_shaft_fatigue_safety_factors,\n    evaluate_shaft_fatigue_from_table15_1,\n)
from .shaft_geometry import (
    ShaftGeometrySegment,
    SteppedShaftGeometry,
    create_stepped_shaft_geometry,
)
from .shaft_materials import (\n    ShaftAllowableStress,\n    ShaftFatigueLimits,\n    select_shaft_allowable_bending_stress,\n    select_shaft_fatigue_limits,\n)
from .shaft_sections import (
    ShaftSectionModuli,
    calculate_hollow_circular_section_moduli,
    calculate_solid_circular_section_moduli,
)
from .shaft_strength import (
    SolidShaftNominalStress,
    TextbookShaftEquivalentStress,
    TextbookShaftStrengthCheck,
    TorqueLoadCase,
    calculate_solid_circular_shaft_nominal_stress,
    calculate_textbook_shaft_equivalent_stress,
    calculate_textbook_shaft_equivalent_stress_from_section_moduli,
    evaluate_textbook_shaft_bending_strength,
    evaluate_textbook_shaft_strength_from_section_moduli,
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
    "ShaftAllowableStress",
    "ShaftFatigueSafetyCheck",\n    "ShaftFatigueLimits",\n    "TableBackedShaftFatigueCheck",
    "ShaftGeometrySegment",
    "ShaftSectionAnalysis",
    "ShaftSectionModuli",
    "SolidShaftNominalStress",
    "SteppedShaftGeometry",
    "TextbookShaftEquivalentStress",
    "TextbookShaftStrengthCheck",
    "TorqueLoadCase",
    "TransversePointLoad",
    "UniformDistributedLoad",
    "analyze_solid_shaft_section",
    "analyze_stepped_shaft_section",
    "calculate_hollow_circular_section_moduli",
    "calculate_shaft_fatigue_safety_factors",\n    "evaluate_shaft_fatigue_from_table15_1",
    "calculate_shaft_torque_distribution",
    "calculate_simply_supported_shaft",
    "calculate_solid_circular_section_moduli",
    "calculate_solid_circular_shaft_nominal_stress",
    "calculate_textbook_shaft_equivalent_stress",
    "calculate_textbook_shaft_equivalent_stress_from_section_moduli",
    "create_stepped_shaft_geometry",
    "evaluate_textbook_shaft_bending_strength",
    "evaluate_textbook_shaft_strength_from_section_moduli",
    "map_spur_gear_forces_to_shaft",
    "select_shaft_allowable_bending_stress",\n    "select_shaft_fatigue_limits",
]
