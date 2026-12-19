"""Machine-element calculations and statics models."""

from .gear_shaft_loads import GearShaftLoad, map_spur_gear_forces_to_shaft
from .shaft_analysis import (
    ShaftSectionAnalysis,
    analyze_solid_shaft_section,
    analyze_stepped_shaft_section,
)
from .shaft_fatigue_pipeline import (
    ShaftFatiguePipelineResult,
    evaluate_shaft_fatigue_pipeline,
)
from .shaft_fatigue_factors import (
    ShaftFatigueInfluenceFactors,
    calculate_effective_stress_concentration_from_theoretical,
    calculate_shaft_fatigue_influence_factors,
)
from .shaft_fatigue import (
    ShaftFatigueSafetyCheck,
    TableBackedShaftFatigueCheck,
    calculate_shaft_fatigue_safety_factors,
    evaluate_shaft_fatigue_from_table15_1,
)
from .shaft_geometry import (
    ShaftGeometrySegment,
    SteppedShaftGeometry,
    create_stepped_shaft_geometry,
)
from .shaft_materials import (
    ShaftAllowableStress,
    ShaftFatigueLimits,
    select_shaft_allowable_bending_stress,
    select_shaft_fatigue_limits,
)
from .shaft_mean_stress import (
    ShaftMeanStressSensitivity,
    approximate_torsional_phi_from_bending,
    build_shaft_mean_stress_sensitivity,
    calculate_bending_mean_stress_sensitivity_phi,
    calculate_torsional_mean_stress_sensitivity_phi,
)
from .shaft_notch_sensitivity import (
    ShaftNotchSensitivity,
    lookup_steel_notch_sensitivity_q,
)
from .shaft_notches import (
    ShaftNotchCoefficient,
    select_external_spline_effective_stress_concentration,
    select_shaft_keyway_effective_stress_concentration,
)
from .shaft_preliminary_sizing import (
    ShaftTorsionSizingResult,
    calculate_preliminary_shaft_diameter,
)
from .shaft_size_surface_factors import (
    ShaftSizeFactor,
    ShaftSurfaceQualityFactor,
    lookup_shaft_bending_size_factor,
    lookup_shaft_torsional_size_factor,
    lookup_steel_surface_quality_factor,
)
from .couplings import (\n    CouplingCatalogEntry,\n    CouplingSelectionCheck,\n    CouplingServiceFactor,\n    calculate_coupling_design_torque,\n    check_coupling_selection,\n    select_coupling_service_factor,\n)\nfrom .parallel_keys import (
    KeyAllowablePressureRange,
    ParallelKeySize,
    ParallelKeyStrengthCheck,
    calculate_parallel_key_strength_check,
    calculate_parallel_key_working_length,
    select_key_allowable_pressure_range,
    select_parallel_key_size,
    select_standard_parallel_key_length,
)
from .rolling_bearings import (
    BearingDynamicFactors,
    BearingLifeResult,
    BearingLoadFactorRange,
    BearingStaticCheck,
    BearingStaticRequirement,
    calculate_bearing_basic_rating_life,
    calculate_bearing_dynamic_equivalent_load,
    calculate_bearing_static_equivalent_load,
    calculate_required_bearing_dynamic_capacity,
    check_bearing_static_capacity,
    select_bearing_load_factor_range,
    select_bearing_static_safety_requirement,
    select_bearing_temperature_factor,
    select_deep_groove_ball_dynamic_factors,
    select_angular_contact_ball_dynamic_factors,
    select_tapered_roller_dynamic_factors,
    select_self_aligning_bearing_dynamic_factors,
)
from .shaft_sections import (
    ShaftSectionModuli,
    calculate_hollow_circular_section_moduli,
    calculate_keyway_shaft_section_moduli,
    calculate_solid_circular_section_moduli,
    calculate_spline_shaft_section_moduli,
    calculate_transverse_hole_shaft_section_moduli,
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
from .shaft_surface_factors import (
    ShaftStrengtheningFactorRange,
    lookup_shaft_surface_strengthening_factor_range,
)
from .shaft_theoretical_stress_concentration import (
    TheoreticalStressConcentration,
    select_shaft_shoulder_theoretical_stress_concentration,
    select_transverse_hole_theoretical_stress_concentration,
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
    "ShaftFatigueSafetyCheck",
    "ShaftFatigueInfluenceFactors",
    "ShaftFatiguePipelineResult",
    "BearingDynamicFactors",
    "KeyAllowablePressureRange",\n    "CouplingCatalogEntry",\n    "CouplingSelectionCheck",\n    "CouplingServiceFactor",
    "ParallelKeySize",
    "ParallelKeyStrengthCheck",
    "BearingLifeResult",
    "BearingLoadFactorRange",
    "BearingStaticCheck",
    "BearingStaticRequirement",
    "ShaftFatigueLimits",
    "ShaftNotchCoefficient",
    "ShaftNotchSensitivity",
    "ShaftMeanStressSensitivity",
    "ShaftSizeFactor",
    "ShaftSurfaceQualityFactor",
    "TableBackedShaftFatigueCheck",
    "ShaftGeometrySegment",
    "ShaftSectionAnalysis",
    "ShaftSectionModuli",
    "ShaftTorsionSizingResult",
    "ShaftStrengtheningFactorRange",
    "TheoreticalStressConcentration",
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
    "calculate_keyway_shaft_section_moduli",
    "calculate_transverse_hole_shaft_section_moduli",
    "calculate_shaft_fatigue_safety_factors",
    "calculate_effective_stress_concentration_from_theoretical",
    "calculate_bending_mean_stress_sensitivity_phi",
    "calculate_torsional_mean_stress_sensitivity_phi",
    "approximate_torsional_phi_from_bending",
    "build_shaft_mean_stress_sensitivity",
    "calculate_shaft_fatigue_influence_factors",
    "evaluate_shaft_fatigue_pipeline",
    "calculate_bearing_basic_rating_life",
    "calculate_bearing_dynamic_equivalent_load",
    "calculate_bearing_static_equivalent_load",
    "calculate_required_bearing_dynamic_capacity",
    "check_bearing_static_capacity",
    "select_bearing_load_factor_range",
    "select_bearing_static_safety_requirement",
    "select_bearing_temperature_factor",
    "select_deep_groove_ball_dynamic_factors",
    "calculate_parallel_key_strength_check",\n    "calculate_coupling_design_torque",\n    "check_coupling_selection",\n    "select_coupling_service_factor",
    "calculate_parallel_key_working_length",
    "select_key_allowable_pressure_range",
    "select_parallel_key_size",
    "select_standard_parallel_key_length",
    "select_angular_contact_ball_dynamic_factors",
    "select_tapered_roller_dynamic_factors",
    "select_self_aligning_bearing_dynamic_factors",
    "evaluate_shaft_fatigue_from_table15_1",
    "calculate_shaft_torque_distribution",
    "calculate_simply_supported_shaft",
    "calculate_preliminary_shaft_diameter",
    "calculate_solid_circular_section_moduli",
    "calculate_spline_shaft_section_moduli",
    "calculate_solid_circular_shaft_nominal_stress",
    "calculate_textbook_shaft_equivalent_stress",
    "calculate_textbook_shaft_equivalent_stress_from_section_moduli",
    "create_stepped_shaft_geometry",
    "evaluate_textbook_shaft_bending_strength",
    "evaluate_textbook_shaft_strength_from_section_moduli",
    "map_spur_gear_forces_to_shaft",
    "lookup_shaft_surface_strengthening_factor_range",
    "lookup_steel_notch_sensitivity_q",
    "lookup_shaft_bending_size_factor",
    "lookup_shaft_torsional_size_factor",
    "lookup_steel_surface_quality_factor",
    "select_shaft_allowable_bending_stress",
    "select_shaft_fatigue_limits",
    "select_external_spline_effective_stress_concentration",
    "select_shaft_keyway_effective_stress_concentration",
    "select_shaft_shoulder_theoretical_stress_concentration",
    "select_transverse_hole_theoretical_stress_concentration",
]
