import math
import unittest

from mechcalc.machine_elements.shaft_analysis import (\n    analyze_solid_shaft_section,\n    analyze_stepped_shaft_section,\n)\nfrom mechcalc.machine_elements.shaft_geometry import (\n    ShaftGeometrySegment,\n    create_stepped_shaft_geometry,\n)
from mechcalc.machine_elements.shaft_strength import TorqueLoadCase
from mechcalc.machine_elements.shaft_statics import (
    TransversePointLoad,
    calculate_simply_supported_shaft,
)
from mechcalc.machine_elements.shaft_torsion import (
    AppliedShaftTorque,
    calculate_shaft_torque_distribution,
)


class TestCombinedShaftSectionAnalysis(unittest.TestCase):
    def setUp(self):
        self.statics = calculate_simply_supported_shaft(
            2.0, loads=[TransversePointLoad(1.0, force_y_n=-1000.0)]
        )
        self.torsion = calculate_shaft_torque_distribution(
            2.0,
            [AppliedShaftTorque(0.0, 200.0), AppliedShaftTorque(2.0, -200.0)],
        )

    def test_combines_bending_torsion_and_diameter(self):
        result = analyze_solid_shaft_section(
            self.statics, self.torsion, 1.0, 0.05
        )
        self.assertAlmostEqual(result.resultant_bending_moment_nm, 500.0)
        self.assertAlmostEqual(result.internal_torque_nm, -200.0)
        self.assertAlmostEqual(
            result.nominal_stress.bending_stress_pa,
            32.0 * 500.0 / (math.pi * 0.05**3)
        )
        self.assertAlmostEqual(
            result.nominal_stress.torsional_shear_stress_pa,
            16.0 * 200.0 / (math.pi * 0.05**3)
        )

    def test_textbook_equivalent_stress_requires_explicit_torque_load_case(self):
        result = analyze_solid_shaft_section(
            self.statics, self.torsion, 1.0, 0.05,
            torque_load_case=TorqueLoadCase.STEADY
        )
        self.assertIsNotNone(result.textbook_equivalent_stress)
        self.assertAlmostEqual(result.textbook_equivalent_stress.alpha, 0.3)

    def test_nominal_analysis_does_not_guess_textbook_torque_load_case(self):
        result = analyze_solid_shaft_section(
            self.statics, self.torsion, 1.0, 0.05
        )
        self.assertIsNone(result.textbook_equivalent_stress)

    def test_axial_force_is_forwarded_to_stress_calculation(self):
        result = analyze_solid_shaft_section(
            self.statics, self.torsion, 1.0, 0.05, axial_force_n=1000.0
        )
        self.assertGreater(result.nominal_stress.axial_stress_pa, 0.0)

    def test_torque_jump_side_is_respected(self):
        torsion = calculate_shaft_torque_distribution(
            2.0,
            [
                AppliedShaftTorque(0.0, 200.0),
                AppliedShaftTorque(1.0, -80.0),
                AppliedShaftTorque(2.0, -120.0),
            ],
        )
        left = analyze_solid_shaft_section(
            self.statics, torsion, 1.0, 0.05, side="left"
        )
        right = analyze_solid_shaft_section(
            self.statics, torsion, 1.0, 0.05, side="right"
        )
        self.assertAlmostEqual(left.internal_torque_nm, -200.0)
        self.assertAlmostEqual(right.internal_torque_nm, -120.0)
        self.assertGreater(
            left.nominal_stress.torsional_shear_stress_pa,
            right.nominal_stress.torsional_shear_stress_pa
        )

    def test_stepped_section_uses_local_diameter(self):
        geometry = create_stepped_shaft_geometry([
            ShaftGeometrySegment(0.0, 0.5, 0.04),
            ShaftGeometrySegment(0.5, 1.5, 0.03),
            ShaftGeometrySegment(1.5, 2.0, 0.025),
        ])
        result = analyze_stepped_shaft_section(
            self.statics, self.torsion, geometry, 1.0
        )
        self.assertAlmostEqual(result.diameter_m, 0.03)
        self.assertAlmostEqual(
            result.nominal_stress.bending_stress_pa,
            32.0 * result.resultant_bending_moment_nm / (math.pi * 0.03**3)
        )

    def test_stepped_section_shoulder_side_selects_local_diameter(self):
        geometry = create_stepped_shaft_geometry([
            ShaftGeometrySegment(0.0, 1.0, 0.04),
            ShaftGeometrySegment(1.0, 2.0, 0.02),
        ])
        left = analyze_stepped_shaft_section(
            self.statics, self.torsion, geometry, 1.0, side="left"
        )
        right = analyze_stepped_shaft_section(
            self.statics, self.torsion, geometry, 1.0, side="right"
        )
        self.assertAlmostEqual(left.diameter_m, 0.04)
        self.assertAlmostEqual(right.diameter_m, 0.02)
        self.assertGreater(
            right.nominal_stress.bending_stress_pa,
            left.nominal_stress.bending_stress_pa
        )

    def test_stepped_section_requires_matching_torque_length(self):
        geometry = create_stepped_shaft_geometry([
            ShaftGeometrySegment(0.0, 1.0, 0.03)
        ])
        with self.assertRaises(ValueError):
            analyze_stepped_shaft_section(
                self.statics, self.torsion, geometry, 0.5
            )

    def test_rejects_invalid_diameter_and_side(self):
        with self.assertRaises(ValueError):
            analyze_solid_shaft_section(
                self.statics, self.torsion, 1.0, 0.0
            )
        with self.assertRaises(ValueError):
            analyze_solid_shaft_section(
                self.statics, self.torsion, 1.0, 0.05, side="middle"
            )


if __name__ == "__main__":
    unittest.main()
