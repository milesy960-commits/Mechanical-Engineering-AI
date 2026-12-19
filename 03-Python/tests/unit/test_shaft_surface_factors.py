import unittest

from mechcalc.machine_elements.shaft_surface_factors import (
    lookup_shaft_surface_strengthening_factor_range,
)


class TestShaftSurfaceStrengtheningFactors(unittest.TestCase):
    def test_high_frequency_quenching_with_stress_concentration(self):
        result = lookup_shaft_surface_strengthening_factor_range(
            "high_frequency_surface_quenching", 15.0, "with_stress_concentration"
        )
        self.assertEqual((result.beta_q_min, result.beta_q_max), (1.6, 2.8))
        self.assertEqual(result.table_id, "附表3-9")

    def test_nitriding_factor_range(self):
        result = lookup_shaft_surface_strengthening_factor_range(
            "nitriding", 12.0, "no_stress_concentration"
        )
        self.assertEqual((result.beta_q_min, result.beta_q_max), (1.15, 1.25))
        self.assertIn("64 HRC", result.notes)

    def test_cyaniding_only_matches_the_listed_diameter(self):
        result = lookup_shaft_surface_strengthening_factor_range(
            "cyaniding", 10.0, "no_stress_concentration"
        )
        self.assertEqual(result.beta_q_min, 1.8)
        with self.assertRaises(ValueError):
            lookup_shaft_surface_strengthening_factor_range(
                "cyaniding", 12.0, "no_stress_concentration"
            )

    def test_shot_peening_with_notch_range(self):
        result = lookup_shaft_surface_strengthening_factor_range(
            "shot_peening", 35.0, "with_stress_concentration"
        )
        self.assertEqual((result.beta_q_min, result.beta_q_max), (1.1, 1.5))
        self.assertEqual(result.table_id, "附表3-11")

    def test_rejects_unsupported_process_or_condition(self):
        with self.assertRaises(ValueError):
            lookup_shaft_surface_strengthening_factor_range(
                "unknown", 10.0, "no_stress_concentration"
            )
        with self.assertRaises(ValueError):
            lookup_shaft_surface_strengthening_factor_range(
                "nitriding", 10.0, "unknown"
            )


if __name__ == "__main__":
    unittest.main()
