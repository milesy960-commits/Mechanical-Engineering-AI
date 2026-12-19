import unittest

from mechcalc.machine_elements.shaft_fatigue_factors import (
    calculate_effective_stress_concentration_from_theoretical,
    calculate_shaft_fatigue_influence_factors,
)


class TestShaftFatigueInfluenceFactors(unittest.TestCase):
    def test_effective_notch_factor_from_alpha_and_q(self):
        self.assertAlmostEqual(
            calculate_effective_stress_concentration_from_theoretical(2.0, 0.5),
            1.5
        )

    def test_combined_factors_match_textbook_equations_3_12_and_3_16(self):
        result = calculate_shaft_fatigue_influence_factors(
            effective_bending_notch_factor=1.5,
            effective_torsion_notch_factor=1.7,
            bending_size_factor=0.8,
            torsion_size_factor=0.9,
            bending_surface_quality_factor=0.85,
            torsion_surface_quality_factor=0.85,
            surface_strengthening_factor=1.2,
        )
        expected_sigma = (1.5 / 0.8 + 1 / 0.85 - 1) / 1.2
        expected_tau = (1.7 / 0.9 + 1 / 0.85 - 1) / 1.2
        self.assertAlmostEqual(result.combined_bending_factor_K_sigma, expected_sigma)
        self.assertAlmostEqual(result.combined_torsion_factor_K_tau, expected_tau)
        self.assertEqual(result.bending_equation_id, "式(3-12)")
        self.assertEqual(result.torsion_equation_id, "式(3-16)")

    def test_untreated_surface_must_be_explicitly_entered(self):
        result = calculate_shaft_fatigue_influence_factors(
            1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0
        )
        self.assertAlmostEqual(result.combined_bending_factor_K_sigma, 1.0)
        self.assertAlmostEqual(result.combined_torsion_factor_K_tau, 1.0)

    def test_rejects_theoretical_alpha_below_one_and_q_out_of_range(self):
        with self.assertRaises(ValueError):
            calculate_effective_stress_concentration_from_theoretical(0.9, 0.5)
        with self.assertRaises(ValueError):
            calculate_effective_stress_concentration_from_theoretical(2.0, 1.1)

    def test_rejects_invalid_correction_factors(self):
        with self.assertRaises(ValueError):
            calculate_shaft_fatigue_influence_factors(1.0, 1.0, 0.0, 1.0, 1.0, 1.0, 1.0)
        with self.assertRaises(ValueError):
            calculate_shaft_fatigue_influence_factors(1.0, 1.0, 1.0, 1.0, 1.1, 1.0, 1.0)
        with self.assertRaises(ValueError):
            calculate_shaft_fatigue_influence_factors(1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 0.9)


if __name__ == "__main__":
    unittest.main()
