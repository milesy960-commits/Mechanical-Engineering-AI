import math
import unittest

from mechcalc.machine_elements.vbelts import (
    calculate_vbelt_actual_center_distance,
    calculate_vbelt_design_capacity_from_tables,
    calculate_vbelt_center_distance_adjustment_range,
    calculate_vbelt_corrected_power_per_belt,
    calculate_vbelt_count,
    calculate_vbelt_design_capacity_from_tables,
    calculate_vbelt_design_power,
    calculate_vbelt_driven_speed,
    calculate_vbelt_initial_tension,
    calculate_vbelt_preliminary_center_distance_range,
    calculate_vbelt_shaft_load,
    calculate_vbelt_small_pulley_wrap_angle,
    calculate_vbelt_speed,
    calculate_vbelt_theoretical_length,
    select_standard_vbelt_pulley_diameter,
    select_vbelt_basic_power_per_belt,
    select_vbelt_linear_mass,
    select_vbelt_minimum_diameter,
    select_vbelt_power_increment,
    select_vbelt_service_factor,
    select_vbelt_wrap_angle_factor,
    select_vbelt_length_factor,
    select_standard_vbelt_length,
)


class TestVBeltDesign(unittest.TestCase):
    def test_table8_8_service_factor_for_small_load_variation(self):
        self.assertEqual(select_vbelt_service_factor("small", "light", 16), 1.2)
        self.assertEqual(select_vbelt_service_factor("small", "heavy", 16), 1.3)

    def test_table8_7_minimum_and_table8_9_standard_pulley_diameter(self):
        self.assertEqual(select_vbelt_minimum_diameter("A"), 75.0)
        self.assertEqual(select_standard_vbelt_pulley_diameter("A", 137.0), 140.0)
        self.assertEqual(select_standard_vbelt_pulley_diameter("B", 125.0), 125.0)

    def test_table8_4_basic_power_exact_grid(self):
        self.assertEqual(select_vbelt_basic_power_per_belt("A", 90.0, 1450.0), 1.47)
        self.assertEqual(select_vbelt_basic_power_per_belt("B", 125.0, 1450.0), 2.94)
        self.assertEqual(select_vbelt_basic_power_per_belt("D", 800.0, 1200.0), 42.77)

    def test_table8_4_speed_interpolation_matches_textbook_example_8_3(self):
        self.assertAlmostEqual(
            select_vbelt_basic_power_per_belt("A", 90.0, 1440.0), 1.462, places=9
        )

    def test_table8_4_rejects_missing_cells_and_non_grid_inputs(self):
        with self.assertRaises(ValueError):
            select_vbelt_basic_power_per_belt("D", 800.0, 1450.0)
        with self.assertRaises(ValueError):
            select_vbelt_basic_power_per_belt("A", 90.0, 300.0)
        with self.assertRaises(ValueError):
            select_vbelt_basic_power_per_belt("A", 95.0, 1450.0)
        with self.assertRaises(ValueError):
            select_vbelt_basic_power_per_belt("E", 500.0, 1450.0)

    def test_table8_5_power_increment_exact_grid(self):
        self.assertEqual(select_vbelt_power_increment("Z", 1.05, 1450), 0.01)
        self.assertEqual(select_vbelt_power_increment("A", 1.35, 1450), 0.14)
        self.assertEqual(select_vbelt_power_increment("B", 1.52, 1450), 0.42)
        self.assertEqual(select_vbelt_power_increment("C", 2.0, 2800), 2.51)
        self.assertEqual(select_vbelt_power_increment("Z", 1.50, 1450), 0.02)

    def test_table8_5_speed_interpolation_matches_textbook_example_8_3(self):
        self.assertAlmostEqual(
            select_vbelt_power_increment("A", 3.4, 1440.0), 0.1788, places=9
        )

    def test_full_rated_power_chain_matches_textbook_example_8_3(self):
        result = calculate_vbelt_design_capacity_from_tables(
            transmitted_power_kw=4.0,
            service_factor_KA=1.1,
            belt_type="A",
            small_pulley_diameter_mm=90.0,
            small_pulley_speed_rpm=1440.0,
            transmission_ratio=3.4,
            wrap_angle_deg=154.0,
            standard_belt_length_mm=1640.0,
        )
        self.assertAlmostEqual(result.design_power_kw, 4.4)
        self.assertAlmostEqual(result.basic_power_kw, 1.462, places=9)
        self.assertAlmostEqual(result.increment_power_kw, 0.1788, places=9)
        self.assertAlmostEqual(result.wrap_angle_factor, 0.935, places=9)
        self.assertAlmostEqual(result.length_factor, 0.99, places=9)
        self.assertAlmostEqual(result.corrected_power_per_belt_kw, 1.51880652, places=8)
        self.assertEqual(result.belt_count, 3)

    def test_table8_5_rejects_blank_cells_and_non_grid_inputs(self):
        with self.assertRaises(ValueError):
            select_vbelt_power_increment("D", 2.0, 2000)
        with self.assertRaises(ValueError):
            select_vbelt_power_increment("C", 1.03, 2000)
        with self.assertRaises(ValueError):
            select_vbelt_power_increment("Z", 1.505, 1450)
        with self.assertRaises(ValueError):
            select_vbelt_power_increment("Z", 1.05, 300)
        with self.assertRaises(ValueError):
            select_vbelt_power_increment("E", 1.05, 1450)

    def test_table8_3_linear_mass(self):
        self.assertEqual(select_vbelt_linear_mass("A"), 0.105)
        self.assertEqual(select_vbelt_linear_mass("B"), 0.170)

    def test_table8_6_wrap_angle_factor_interpolation(self):
        self.assertEqual(select_vbelt_wrap_angle_factor(180.0), 1.0)
        self.assertEqual(select_vbelt_wrap_angle_factor(169.0), 0.97)
        self.assertAlmostEqual(select_vbelt_wrap_angle_factor(166.0), 0.965)

    def test_design_power_speed_and_driven_speed(self):
        self.assertAlmostEqual(calculate_vbelt_design_power(3.28, 1.1), 3.608)
        self.assertAlmostEqual(calculate_vbelt_speed(90.0, 720.0), 3.3929, places=4)
        self.assertAlmostEqual(calculate_vbelt_driven_speed(1440.0, 140.0, 280.0, 0.01), 712.8)

    def test_center_distance_range_and_length_geometry(self):
        amin, amax = calculate_vbelt_preliminary_center_distance_range(90.0, 180.0)
        self.assertEqual((amin, amax), (189.0, 540.0))
        ld0 = calculate_vbelt_theoretical_length(400.0, 90.0, 180.0)
        self.assertAlmostEqual(ld0, 1229.1775, places=3)
        actual = calculate_vbelt_actual_center_distance(400.0, 1250.0, ld0)
        self.assertAlmostEqual(actual, 410.4112, places=3)
        adj = calculate_vbelt_center_distance_adjustment_range(actual, 1250.0)
        self.assertAlmostEqual(adj[0], actual - 18.75)
        self.assertAlmostEqual(adj[1], actual + 25.0)

    def test_wrap_angle_and_corrected_power_per_belt(self):
        angle = calculate_vbelt_small_pulley_wrap_angle(90.0, 180.0, 410.0)
        self.assertAlmostEqual(angle, 167.42195, places=3)
        self.assertAlmostEqual(
            calculate_vbelt_corrected_power_per_belt(0.62, 0.092, 0.97, 0.93),
            0.6422952, places=7
        )

    def test_belt_count_initial_tension_and_shaft_load(self):
        z = calculate_vbelt_count(3.61, 0.6422952)
        self.assertEqual(z, 6)
        f0 = calculate_vbelt_initial_tension(3.61, 0.97, z, 3.39, 0.105)
        self.assertAlmostEqual(f0, 141.18, places=2)
        fp = calculate_vbelt_shaft_load(z, f0, 167.42)
        self.assertAlmostEqual(fp, 1683.96, places=1)

    def test_table8_2_4_5_6_8_complete_capacity_chain(self):
        result = calculate_vbelt_design_capacity_from_tables(
            transmitted_power_kw=4.0,
            service_factor_KA=1.2,
            belt_type="A",
            small_pulley_diameter_mm=140.0,
            small_pulley_speed_rpm=1450.0,
            transmission_ratio=2.0,
            wrap_angle_deg=169.0,
            standard_belt_length_mm=1640.0,
        )
        self.assertAlmostEqual(result.design_power_kw, 4.8)
        self.assertAlmostEqual(result.basic_power_kw, 2.99)
        self.assertAlmostEqual(result.increment_power_kw, 0.18)
        self.assertAlmostEqual(result.wrap_angle_factor, 0.97)
        self.assertAlmostEqual(result.length_factor, 0.99)
        self.assertAlmostEqual(result.corrected_power_per_belt_kw, 3.044151)
        self.assertEqual(result.belt_count, 2)

    def test_table8_2_standard_length_factors(self):
        self.assertEqual(select_vbelt_length_factor("A", 1640).length_factor, 0.99)
        self.assertEqual(select_vbelt_length_factor("B", 3600).length_factor, 1.09)
        self.assertEqual(select_vbelt_length_factor("C", 6100).length_factor, 1.11)
        self.assertEqual(select_vbelt_length_factor("D", 15200).length_factor, 1.21)
        self.assertEqual(select_vbelt_length_factor("E", 16800).length_factor, 1.19)

    def test_select_standard_length_and_flag_anomalous_printed_value(self):
        a_length = select_standard_vbelt_length("A", 1500)
        self.assertEqual(a_length.standard_length_mm, 1550.0)
        self.assertEqual(a_length.length_factor, 0.98)
        z_length = select_standard_vbelt_length("Z", 1500)
        self.assertEqual(z_length.standard_length_mm, 1540.0)
        self.assertEqual(z_length.length_factor, 1.54)
        self.assertIsNotNone(z_length.warning)

    def test_rejects_nonstandard_belt_length(self):
        with self.assertRaises(ValueError):
            select_vbelt_length_factor("A", 1501)
        with self.assertRaises(ValueError):
            select_standard_vbelt_length("E", 20000)

    def test_rejects_invalid_table_values_and_geometry(self):
        with self.assertRaises(ValueError):
            select_vbelt_service_factor("unknown", "light", 16)
        with self.assertRaises(ValueError):
            select_standard_vbelt_pulley_diameter("A", 900.0)
        with self.assertRaises(ValueError):
            select_vbelt_wrap_angle_factor(80.0)
        with self.assertRaises(ValueError):
            calculate_vbelt_initial_tension(3.0, 0.97, 0, 3.0, 0.1)


if __name__ == "__main__":
    unittest.main()
