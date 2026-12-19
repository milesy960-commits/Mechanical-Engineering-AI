import math
import unittest

from mechcalc.transmission.v_belt import (
    calculate_v_belt_design_power,
    calculate_v_belt_geometry,
    calculate_v_belt_power_capacity,
    calculate_v_belt_tension_and_shaft_force,
)


class TestOrdinaryVBeltDesign(unittest.TestCase):
    def test_design_power_matches_textbook_example(self):
        self.assertAlmostEqual(calculate_v_belt_design_power(4.0, 1.1), 4.4)

    def test_geometry_matches_textbook_example_8_3(self):
        result = calculate_v_belt_geometry(
            driver_speed_rpm=1440.0,
            small_pulley_diameter_mm=90.0,
            large_pulley_diameter_mm=315.0,
            preliminary_center_distance_mm=500.0,
            standard_belt_length_mm=1640.0,
            slip_ratio=0.015,
        )
        expected_ld0 = (
            2 * 500 + math.pi / 2 * (90 + 315) + (315 - 90) ** 2 / (4 * 500)
        )
        expected_center = 500 + (1640 - expected_ld0) / 2
        expected_wrap = 180 - 57.3 * (315 - 90) / expected_center
        self.assertAlmostEqual(result.belt_speed_m_s, math.pi * 90 * 1440 / 60000)
        self.assertAlmostEqual(result.theoretical_belt_length_mm, expected_ld0)
        self.assertAlmostEqual(result.actual_center_distance_mm, expected_center)
        self.assertAlmostEqual(result.small_pulley_wrap_angle_deg, expected_wrap)
        self.assertAlmostEqual(result.small_pulley_wrap_angle_deg, 154.0, delta=0.5)
        self.assertTrue(result.belt_speed_within_recommended_range)
        self.assertTrue(result.wrap_angle_meets_minimum)
        self.assertTrue(result.center_distance_within_adjustment_range)

    def test_rated_power_and_belt_count_match_textbook_example(self):
        result = calculate_v_belt_power_capacity(
            design_power_kw=4.4,
            base_rated_power_per_belt_kw=1.462,
            additional_power_per_belt_kw=0.179,
            wrap_angle_factor=0.935,
            length_factor=0.99,
        )
        expected_single_belt = (1.462 + 0.179) * 0.935 * 0.99
        self.assertAlmostEqual(result.single_belt_rated_power_kw, expected_single_belt)
        self.assertAlmostEqual(result.required_belt_count_exact, 4.4 / expected_single_belt)
        self.assertEqual(result.selected_belt_count, 3)
        self.assertGreaterEqual(result.total_rated_capacity_kw, 4.4)

    def test_initial_tension_and_shaft_force_match_textbook_example(self):
        result = calculate_v_belt_tension_and_shaft_force(
            design_power_kw=4.4,
            wrap_angle_factor=0.935,
            selected_belt_count=3,
            belt_speed_m_s=6.79,
            belt_mass_per_length_kg_m=0.105,
            small_pulley_wrap_angle_deg=154.0,
        )
        self.assertAlmostEqual(result.initial_tension_per_belt_n, 185.6, delta=0.1)
        self.assertAlmostEqual(result.shaft_pressure_force_n, 1085.1, delta=0.2)
        self.assertIn("式(8-31)", result.formula_ids)

    def test_rejects_invalid_design_inputs(self):
        with self.assertRaises(ValueError):
            calculate_v_belt_design_power(0, 1.1)
        with self.assertRaises(ValueError):
            calculate_v_belt_geometry(1440, 90, 90, 500, 1640, 0.015)
        with self.assertRaises(ValueError):
            calculate_v_belt_geometry(1440, 90, 315, 500, 1640, 1.0)
        with self.assertRaises(ValueError):
            calculate_v_belt_power_capacity(4.4, 0, 0.179, 0.935, 0.99)
        with self.assertRaises(ValueError):
            calculate_v_belt_tension_and_shaft_force(
                4.4, 0.935, 0, 6.79, 0.105, 154
            )


if __name__ == "__main__":
    unittest.main()
