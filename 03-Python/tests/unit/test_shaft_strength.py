import math
import unittest

from mechcalc.machine_elements.shaft_strength import (
    TorqueLoadCase,
    calculate_solid_circular_shaft_nominal_stress,
    calculate_textbook_shaft_equivalent_stress,
    calculate_textbook_shaft_equivalent_stress_from_section_moduli,
    evaluate_textbook_shaft_bending_strength,
    evaluate_textbook_shaft_strength_from_section_moduli,
)
from mechcalc.machine_elements.shaft_sections import (
    calculate_hollow_circular_section_moduli,
    calculate_keyway_shaft_section_moduli,
    calculate_solid_circular_section_moduli,
    calculate_spline_shaft_section_moduli,
    calculate_transverse_hole_shaft_section_moduli,
)


class TestSolidShaftNominalStress(unittest.TestCase):
    def test_bending_and_torsion_hand_calculation(self):
        result = calculate_solid_circular_shaft_nominal_stress(
            0.02, 100.0, 50.0
        )
        self.assertAlmostEqual(
            result.bending_stress_pa, 32.0 * 100.0 / (math.pi * 0.02**3)
        )
        self.assertAlmostEqual(
            result.torsional_shear_stress_pa,
            16.0 * 50.0 / (math.pi * 0.02**3)
        )
        self.assertAlmostEqual(
            result.von_mises_stress_pa,
            math.sqrt(result.bending_stress_pa**2
                      + 3.0 * result.torsional_shear_stress_pa**2)
        )

    def test_axial_stress_sign_and_conservative_combination(self):
        tension = calculate_solid_circular_shaft_nominal_stress(
            0.02, 10.0, 0.0, 1000.0
        )
        compression = calculate_solid_circular_shaft_nominal_stress(
            0.02, 10.0, 0.0, -1000.0
        )
        self.assertGreater(tension.axial_stress_pa, 0.0)
        self.assertLess(compression.axial_stress_pa, 0.0)
        self.assertAlmostEqual(
            tension.maximum_absolute_normal_stress_pa,
            compression.maximum_absolute_normal_stress_pa
        )

    def test_pure_axial_case(self):
        result = calculate_solid_circular_shaft_nominal_stress(
            0.01, 0.0, 0.0, 500.0
        )
        expected = 500.0 / (math.pi * 0.01**2 / 4.0)
        self.assertAlmostEqual(result.axial_stress_pa, expected)
        self.assertAlmostEqual(result.von_mises_stress_pa, expected)
        self.assertAlmostEqual(result.maximum_shear_stress_pa, expected / 2.0)

    def test_pure_torsion_case(self):
        result = calculate_solid_circular_shaft_nominal_stress(
            0.02, 0.0, 100.0
        )
        self.assertEqual(result.bending_stress_pa, 0.0)
        self.assertAlmostEqual(
            result.maximum_shear_stress_pa,
            result.torsional_shear_stress_pa
        )

    def test_textbook_equivalent_stress_matches_equation_15_5(self):
        result = calculate_textbook_shaft_equivalent_stress(
            0.02, 100.0, 50.0, TorqueLoadCase.STEADY
        )
        section_modulus = math.pi * 0.02**3 / 32.0
        expected = math.sqrt(100.0**2 + (0.3 * 50.0)**2) / section_modulus
        self.assertAlmostEqual(result.alpha, 0.3)
        self.assertAlmostEqual(result.section_modulus_m3, section_modulus)
        self.assertAlmostEqual(result.equivalent_stress_pa, expected)

    def test_textbook_torque_load_case_factors(self):
        expected_alpha = {
            TorqueLoadCase.STEADY: 0.3,
            TorqueLoadCase.PULSATING: 0.6,
            TorqueLoadCase.ALTERNATING: 1.0,
        }
        for load_case, alpha in expected_alpha.items():
            with self.subTest(load_case=load_case):
                result = calculate_textbook_shaft_equivalent_stress(
                    0.02, 100.0, 50.0, load_case
                )
                self.assertAlmostEqual(result.alpha, alpha)

    def test_textbook_equivalent_stress_with_zero_torque(self):
        result = calculate_textbook_shaft_equivalent_stress(
            0.02, 100.0, 0.0, TorqueLoadCase.ALTERNATING
        )
        expected = 100.0 / (math.pi * 0.02**3 / 32.0)
        self.assertAlmostEqual(result.equivalent_stress_pa, expected)

    def test_textbook_equivalent_stress_rejects_unknown_load_case(self):
        with self.assertRaises(ValueError):
            calculate_textbook_shaft_equivalent_stress(
                0.02, 100.0, 50.0, "unknown"
            )

    def test_textbook_strength_check_uses_table_15_1_and_passes(self):
        result = evaluate_textbook_shaft_bending_strength(
            0.05, 100.0, 0.0, TorqueLoadCase.STEADY,
            "45", "normalizing", blank_diameter_mm=60.0
        )
        self.assertTrue(result.passes)
        self.assertEqual(result.allowable_stress.allowable_bending_stress_mpa, 55.0)
        self.assertLess(result.utilization_ratio, 1.0)

    def test_textbook_strength_check_rejects_over_allowable_stress(self):
        result = evaluate_textbook_shaft_bending_strength(
            0.05, 1000.0, 0.0, TorqueLoadCase.STEADY,
            "45", "normalizing", blank_diameter_mm=60.0
        )
        self.assertFalse(result.passes)
        self.assertGreater(result.utilization_ratio, 1.0)
        self.assertLess(result.stress_margin_mpa, 0.0)

    def test_table_lookup_uses_blank_diameter_not_finished_diameter(self):
        with self.assertRaises(ValueError):
            evaluate_textbook_shaft_bending_strength(
                0.05, 100.0, 0.0, TorqueLoadCase.STEADY,
                "20Cr", "carburizing_quenching_and_tempering",
                blank_diameter_mm=80.0
            )

    def test_textbook_strength_check_requires_table_match(self):
        with self.assertRaises(ValueError):
            evaluate_textbook_shaft_bending_strength(
                0.05, 100.0, 0.0, TorqueLoadCase.STEADY,
                "45", "unknown_treatment", blank_diameter_mm=60.0
            )

    def test_table_15_4_solid_section_moduli(self):
        result = calculate_solid_circular_section_moduli(0.02)
        self.assertAlmostEqual(result.bending_section_modulus_m3,
                               math.pi * 0.02**3 / 32.0)
        self.assertAlmostEqual(result.torsional_section_modulus_m3,
                               math.pi * 0.02**3 / 16.0)

    def test_hollow_section_with_zero_bore_matches_solid_section(self):
        solid = calculate_solid_circular_section_moduli(0.04)
        hollow = calculate_hollow_circular_section_moduli(0.04, 0.0)
        self.assertAlmostEqual(hollow.bending_section_modulus_m3,
                               solid.bending_section_modulus_m3)
        self.assertAlmostEqual(hollow.torsional_section_modulus_m3,
                               solid.torsional_section_modulus_m3)

    def test_hollow_section_moduli_match_table_15_4(self):
        outer, inner = 0.04, 0.02
        beta = inner / outer
        hollow = calculate_hollow_circular_section_moduli(outer, inner)
        self.assertAlmostEqual(
            hollow.bending_section_modulus_m3,
            math.pi * outer**3 / 32.0 * (1.0 - beta**4)
        )
        self.assertAlmostEqual(
            hollow.torsional_section_modulus_m3,
            math.pi * outer**3 / 16.0 * (1.0 - beta**4)
        )

    def test_general_section_moduli_equivalent_stress(self):
        section = calculate_hollow_circular_section_moduli(0.04, 0.02)
        result = calculate_textbook_shaft_equivalent_stress_from_section_moduli(
            100.0, 50.0,
            section.bending_section_modulus_m3,
            section.torsional_section_modulus_m3,
            TorqueLoadCase.PULSATING
        )
        expected = math.sqrt(
            (100.0 / section.bending_section_modulus_m3)**2
            + 4.0 * (0.6 * 50.0 / section.torsional_section_modulus_m3)**2
        )
        self.assertAlmostEqual(result.equivalent_stress_pa, expected)

    def test_rejects_invalid_hollow_section_dimensions(self):
        with self.assertRaises(ValueError):
            calculate_hollow_circular_section_moduli(0.04, 0.04)
        with self.assertRaises(ValueError):
            calculate_hollow_circular_section_moduli(0.04, -0.01)
        with self.assertRaises(ValueError):
            calculate_textbook_shaft_equivalent_stress_from_section_moduli(
                100.0, 50.0, 0.0, 1e-6, TorqueLoadCase.STEADY
            )

    def test_chapter_15_gearbox_shaft_example_section_c_benchmark(self):
        # Table 15-4 approximate W/WT for d=70 mm; example page 397 (PDF 400).
        w = 0.1 * 0.07**3
        wt = 0.2 * 0.07**3
        result = evaluate_textbook_shaft_strength_from_section_moduli(
            270938.0 / 1000.0,
            9.6e5 / 1000.0,
            w,
            wt,
            TorqueLoadCase.PULSATING,
            "45",
            "quenching_and_tempering",
            blank_diameter_mm=100.0,
        )
        self.assertAlmostEqual(result.equivalent_stress.equivalent_stress_pa / 1e6,
                               18.56, places=2)
        self.assertEqual(result.allowable_stress.allowable_bending_stress_mpa, 60.0)
        self.assertTrue(result.passes)

    def test_chapter_15_section_iv_left_stress_benchmark(self):
        w = 0.1 * 0.065**3
        wt = 0.2 * 0.065**3
        result = calculate_textbook_shaft_equivalent_stress_from_section_moduli(
            133561.0 / 1000.0,
            9.6e5 / 1000.0,
            w,
            wt,
            TorqueLoadCase.PULSATING,
        )
        sigma_b_mpa = (133561.0 / (0.1 * 65.0**3))
        tau_mpa = (9.6e5 / (0.2 * 65.0**3))
        self.assertAlmostEqual(sigma_b_mpa, 4.86, places=2)
        self.assertAlmostEqual(tau_mpa, 17.48, places=2)
        self.assertGreater(result.equivalent_stress_pa / 1e6, sigma_b_mpa)

    def test_hollow_section_strength_check_uses_table_allowable(self):
        section = calculate_hollow_circular_section_moduli(0.04, 0.02)
        result = evaluate_textbook_shaft_strength_from_section_moduli(
            10.0, 20.0,
            section.bending_section_modulus_m3,
            section.torsional_section_modulus_m3,
            TorqueLoadCase.STEADY,
            "45", "normalizing",
            blank_diameter_mm=50.0,
        )
        self.assertEqual(result.allowable_stress.allowable_bending_stress_mpa, 55.0)
        self.assertTrue(result.passes)

    def test_table_15_4_single_keyway_section_moduli(self):
        d, b, t = 0.05, 0.014, 0.005
        result = calculate_keyway_shaft_section_moduli(d, b, t)
        expected_reduction = b * t * (d - t)**2 / (2.0 * d)
        self.assertAlmostEqual(result.bending_section_modulus_m3,
                               math.pi*d**3/32.0 - expected_reduction)
        self.assertAlmostEqual(result.torsional_section_modulus_m3,
                               math.pi*d**3/16.0 - expected_reduction)
        self.assertEqual(result.section_type, "single_keyway")

    def test_table_15_4_two_opposed_keyways_section_moduli(self):
        d, b, t = 0.05, 0.014, 0.005
        result = calculate_keyway_shaft_section_moduli(
            d, b, t, keyway_count=2
        )
        expected_reduction = b * t * (d - t)**2 / d
        self.assertAlmostEqual(result.bending_section_modulus_m3,
                               math.pi*d**3/32.0 - expected_reduction)
        self.assertAlmostEqual(result.torsional_section_modulus_m3,
                               math.pi*d**3/16.0 - expected_reduction)
        self.assertEqual(result.section_type, "two_opposed_keyways")

    def test_table_15_4_transverse_hole_section_moduli(self):
        d, d1 = 0.05, 0.006
        result = calculate_transverse_hole_shaft_section_moduli(d, d1)
        self.assertAlmostEqual(result.bending_section_modulus_m3,
                               math.pi*d**3/32.0*(1.0-1.54*d1/d))
        self.assertAlmostEqual(result.torsional_section_modulus_m3,
                               math.pi*d**3/16.0*(1.0-d1/d))

    def test_rejects_invalid_keyway_and_hole_dimensions(self):
        with self.assertRaises(ValueError):
            calculate_keyway_shaft_section_moduli(0.05, 0.0, 0.005)
        with self.assertRaises(ValueError):
            calculate_keyway_shaft_section_moduli(
                0.05, 0.014, 0.005, keyway_count=3
            )
        with self.assertRaises(ValueError):
            calculate_transverse_hole_shaft_section_moduli(0.05, 0.05)

    def test_table_15_4_spline_section_moduli(self):
        d, D, z, b = 0.03, 0.034, 8, 0.004
        result = calculate_spline_shaft_section_moduli(d, D, z, b)
        numerator = (
            math.pi*d**4 + (D-d)*(D+d)**2*z*b
        )
        self.assertAlmostEqual(result.bending_section_modulus_m3,
                               numerator/(32.0*D))
        self.assertAlmostEqual(result.torsional_section_modulus_m3,
                               numerator/(16.0*D))
        self.assertEqual(result.section_type, "spline_shaft")
        self.assertAlmostEqual(result.outer_diameter_m, D)
        self.assertAlmostEqual(result.inner_diameter_m, d)

    def test_rejects_invalid_spline_geometry(self):
        with self.assertRaises(ValueError):
            calculate_spline_shaft_section_moduli(0.034, 0.03, 8, 0.004)
        with self.assertRaises(ValueError):
            calculate_spline_shaft_section_moduli(0.03, 0.034, 0, 0.004)
        with self.assertRaises(ValueError):
            calculate_spline_shaft_section_moduli(0.03, 0.034, 8, 0.0)

    def test_rejects_non_positive_diameter_and_negative_magnitudes(self):
        with self.assertRaises(ValueError):
            calculate_solid_circular_shaft_nominal_stress(0.0, 1.0, 1.0)
        with self.assertRaises(ValueError):
            calculate_solid_circular_shaft_nominal_stress(0.02, -1.0, 1.0)
        with self.assertRaises(ValueError):
            calculate_solid_circular_shaft_nominal_stress(0.02, 1.0, -1.0)

    def test_rejects_non_finite_values(self):
        with self.assertRaises(ValueError):
            calculate_solid_circular_shaft_nominal_stress(
                float("nan"), 1.0, 1.0
            )
        with self.assertRaises(ValueError):
            calculate_solid_circular_shaft_nominal_stress(
                0.02, 1.0, float("inf")
            )


if __name__ == "__main__":
    unittest.main()
