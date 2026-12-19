import unittest

from mechcalc.machine_elements.shaft_fatigue import (
    evaluate_shaft_fatigue_from_table15_1,
)


class TestTextbookFigure15_26FatigueRegression(unittest.TestCase):
    def test_section_iv_left_fatigue_safety_factors_match_textbook(self):
        result = evaluate_shaft_fatigue_from_table15_1(
            material_grade="45",
            heat_treatment="quenching_and_tempering",
            blank_diameter_mm=65.0,
            bending_stress_amplitude_mpa=4.86,
            bending_mean_stress_mpa=0.0,
            torsional_stress_amplitude_mpa=8.74,
            torsional_mean_stress_mpa=8.74,
            bending_effective_stress_concentration=2.80,
            torsion_effective_stress_concentration=1.62,
            bending_mean_stress_sensitivity=0.10,
            torsion_mean_stress_sensitivity=0.05,
            required_safety_factor=1.5,
        )
        self.assertEqual(result.material_limits.bending_fatigue_limit_mpa, 275)
        self.assertEqual(result.material_limits.shear_fatigue_limit_mpa, 155)
        self.assertAlmostEqual(result.fatigue_check.bending_safety_factor, 20.21, places=2)
        self.assertAlmostEqual(result.fatigue_check.torsion_safety_factor, 10.62, places=2)
        self.assertAlmostEqual(result.fatigue_check.combined_safety_factor, 9.40, places=2)
        self.assertTrue(result.fatigue_check.passes)


if __name__ == "__main__":
    unittest.main()
