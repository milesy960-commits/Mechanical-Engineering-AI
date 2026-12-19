import math
import unittest

from mechcalc.machine_elements.shaft_fatigue import (
    calculate_shaft_fatigue_safety_factors,
)


class TestShaftFatigueSafetyFactors(unittest.TestCase):
    def test_chapter_15_worked_example_benchmark(self):
        result = calculate_shaft_fatigue_safety_factors(
            bending_fatigue_limit_mpa=275.0,
            shear_fatigue_limit_mpa=155.0,
            bending_stress_amplitude_mpa=4.86,
            bending_mean_stress_mpa=0.0,
            torsional_stress_amplitude_mpa=17.48 / 2.0,
            torsional_mean_stress_mpa=17.48 / 2.0,
            bending_effective_stress_concentration=2.80,
            torsion_effective_stress_concentration=1.62,
            bending_mean_stress_sensitivity=0.1,
            torsion_mean_stress_sensitivity=0.05,
            required_safety_factor=1.5,
        )
        self.assertAlmostEqual(result.bending_safety_factor, 20.21, places=2)
        self.assertAlmostEqual(result.torsion_safety_factor, 10.62, places=2)
        self.assertAlmostEqual(result.combined_safety_factor, 9.40, places=2)
        self.assertTrue(result.passes)

    def test_combined_safety_factor_matches_equation_15_6(self):
        result = calculate_shaft_fatigue_safety_factors(
            275.0, 155.0, 4.86, 0.0, 8.74, 8.74,
            2.80, 1.62, 0.1, 0.05, 1.5
        )
        expected = (
            result.bending_safety_factor * result.torsion_safety_factor
            / math.sqrt(result.bending_safety_factor**2
                        + result.torsion_safety_factor**2)
        )
        self.assertAlmostEqual(result.combined_safety_factor, expected)

    def test_reports_failure_below_required_safety_factor(self):
        result = calculate_shaft_fatigue_safety_factors(
            100.0, 80.0, 40.0, 10.0, 30.0, 15.0,
            2.0, 2.0, 0.2, 0.2, 1.5
        )
        self.assertFalse(result.passes)
        self.assertLess(result.combined_safety_factor, 1.5)

    def test_zero_mean_stress_sensitivity_is_supported(self):
        result = calculate_shaft_fatigue_safety_factors(
            275.0, 155.0, 4.86, 0.0, 8.74, 8.74,
            2.80, 1.62, 0.0, 0.0, 1.5
        )
        self.assertGreater(result.combined_safety_factor, 0.0)

    def test_rejects_non_positive_fatigue_limits_and_factors(self):
        with self.assertRaises(ValueError):
            calculate_shaft_fatigue_safety_factors(
                0.0, 155.0, 4.86, 0.0, 8.74, 8.74,
                2.8, 1.62, 0.1, 0.05, 1.5
            )
        with self.assertRaises(ValueError):
            calculate_shaft_fatigue_safety_factors(
                275.0, 155.0, 4.86, 0.0, 8.74, 8.74,
                0.0, 1.62, 0.1, 0.05, 1.5
            )

    def test_rejects_non_finite_or_non_positive_denominator(self):
        with self.assertRaises(ValueError):
            calculate_shaft_fatigue_safety_factors(
                275.0, 155.0, float("inf"), 0.0, 8.74, 8.74,
                2.8, 1.62, 0.1, 0.05, 1.5
            )
        with self.assertRaises(ValueError):
            calculate_shaft_fatigue_safety_factors(
                275.0, 155.0, 0.0, 0.0, 8.74, 8.74,
                2.8, 1.62, 0.1, 0.05, 1.5
            )


if __name__ == "__main__":
    unittest.main()
