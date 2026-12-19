import unittest

from mechcalc.machine_elements.parallel_keys import (
    calculate_parallel_key_strength_check,
    calculate_parallel_key_working_length,
    select_key_allowable_pressure_range,
    select_parallel_key_size,
    select_standard_parallel_key_length,
)


class TestParallelKeys(unittest.TestCase):
    def test_table6_1_selects_key_cross_section_by_shaft_diameter(self):
        size = select_parallel_key_size(35.0)
        self.assertEqual((size.width_b_mm, size.height_h_mm), (10, 8))
        self.assertEqual((size.key_length_min_mm, size.key_length_max_mm), (22, 110))
        self.assertEqual(size.table_id, "表6-1")

    def test_table6_1_boundary_selection(self):
        self.assertEqual(select_parallel_key_size(30.0).width_b_mm, 8)
        self.assertEqual(select_parallel_key_size(30.01).width_b_mm, 10)
        self.assertEqual(select_parallel_key_size(65.0).width_b_mm, 18)

    def test_select_standard_length_within_hub_and_table_limits(self):
        self.assertEqual(select_standard_parallel_key_length(35.0, 63.0), 63)
        self.assertEqual(select_standard_parallel_key_length(35.0, 50.0), 45)

    def test_working_length_for_A_B_C_key_ends(self):
        self.assertEqual(calculate_parallel_key_working_length("A", 70.0, 18.0), 52.0)
        self.assertEqual(calculate_parallel_key_working_length("B", 70.0, 18.0), 70.0)
        self.assertEqual(calculate_parallel_key_working_length("C", 70.0, 18.0), 61.0)

    def test_table6_2_allowable_pressure_ranges(self):
        steel = select_key_allowable_pressure_range("steel", "light_impact")
        cast_iron = select_key_allowable_pressure_range("cast_iron", "impact")
        self.assertEqual((steel.minimum_mpa, steel.maximum_mpa), (100, 120))
        self.assertEqual((cast_iron.minimum_mpa, cast_iron.maximum_mpa), (30, 45))
        self.assertEqual(cast_iron.table_id, "表6-2")

    def test_A9_reference_key_pressure_and_shear_calculation(self):
        result = calculate_parallel_key_strength_check(
            torque_nm=278.86593,
            shaft_diameter_mm=65.0,
            width_b_mm=18.0,
            height_h_mm=11.0,
            nominal_length_mm=70.0,
            key_type="A",
            allowable_compressive_stress_mpa=100.0,
            allowable_shear_stress_mpa=50.0,
        )
        self.assertEqual(result.working_length_mm, 52.0)
        self.assertAlmostEqual(result.compressive_stress_mpa, 30.0, places=2)
        self.assertAlmostEqual(result.shear_stress_mpa, 9.17, places=2)
        self.assertTrue(result.passes)

    def test_compression_is_primary_and_shear_is_optional(self):
        result = calculate_parallel_key_strength_check(
            100.0, 35.0, 10.0, 8.0, 45.0, "A", 100.0
        )
        self.assertTrue(result.compressive_passes)
        self.assertFalse(result.shear_check_performed)
        self.assertIsNone(result.shear_passes)
        self.assertTrue(result.passes)

    def test_rejects_invalid_diameters_lengths_and_key_types(self):
        with self.assertRaises(ValueError):
            select_parallel_key_size(5.0)
        with self.assertRaises(ValueError):
            select_standard_parallel_key_length(35.0, 10.0)
        with self.assertRaises(ValueError):
            calculate_parallel_key_working_length("D", 40.0, 8.0)
        with self.assertRaises(ValueError):
            calculate_parallel_key_strength_check(
                100.0, 35.0, 10.0, 8.0, 45.0, "A", 0.0
            )


if __name__ == "__main__":
    unittest.main()
