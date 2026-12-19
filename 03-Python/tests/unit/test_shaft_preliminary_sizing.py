import math
import unittest

from mechcalc.machine_elements.shaft_preliminary_sizing import (
    calculate_preliminary_shaft_diameter,
)


class TestPreliminaryShaftSizing(unittest.TestCase):
    def test_solid_shaft_sizing_matches_textbook_equation_15_2(self):
        result = calculate_preliminary_shaft_diameter(
            "45", 35.0, 5.5, 960.0
        )
        expected_a0 = (9_550_000.0 / (0.2 * 35.0)) ** (1.0 / 3.0)
        expected_d = expected_a0 * (5.5 / 960.0) ** (1.0 / 3.0)
        self.assertAlmostEqual(result.coefficient_a0, expected_a0)
        self.assertAlmostEqual(result.base_minimum_diameter_mm, expected_d)
        self.assertEqual(result.table_id, "表15-3")
        self.assertEqual(result.printed_page, 386)

    def test_hollow_shaft_sizing_matches_textbook_equation_15_3(self):
        result = calculate_preliminary_shaft_diameter(
            "45", 35.0, 5.5, 960.0, hollow_ratio=0.55
        )
        expected = result.coefficient_a0 * (
            5.5 / (960.0 * (1.0 - 0.55**4))
        ) ** (1.0 / 3.0)
        self.assertAlmostEqual(result.base_minimum_diameter_mm, expected)
        self.assertGreater(result.base_minimum_diameter_mm,
                           calculate_preliminary_shaft_diameter(
                               "45", 35.0, 5.5, 960.0
                           ).base_minimum_diameter_mm)

    def test_keyway_allowance_small_diameter_ranges(self):
        one = calculate_preliminary_shaft_diameter(
            "45", 45.0, 1.0, 1500.0,
            keyway_count=1, keyway_allowance_percent=6.0
        )
        self.assertAlmostEqual(one.adjusted_minimum_diameter_mm,
                               one.base_minimum_diameter_mm * 1.06)
        two = calculate_preliminary_shaft_diameter(
            "45", 45.0, 1.0, 1500.0,
            keyway_count=2, keyway_allowance_percent=12.0
        )
        self.assertAlmostEqual(two.adjusted_minimum_diameter_mm,
                               two.base_minimum_diameter_mm * 1.12)

    def test_keyway_allowance_large_diameter_fixed_values(self):
        one = calculate_preliminary_shaft_diameter(
            "Q235A_20", 15.0, 100.0, 100.0,
            keyway_count=1, keyway_allowance_percent=3.0
        )
        self.assertGreater(one.base_minimum_diameter_mm, 100.0)
        self.assertAlmostEqual(one.adjusted_minimum_diameter_mm,
                               one.base_minimum_diameter_mm * 1.03)

    def test_rejects_out_of_range_material_stress_and_bad_inputs(self):
        with self.assertRaises(ValueError):
            calculate_preliminary_shaft_diameter("45", 50.0, 5.5, 960.0)
        with self.assertRaises(ValueError):
            calculate_preliminary_shaft_diameter("unknown", 35.0, 5.5, 960.0)
        with self.assertRaises(ValueError):
            calculate_preliminary_shaft_diameter("45", 35.0, 5.5, 0.0)
        with self.assertRaises(ValueError):
            calculate_preliminary_shaft_diameter(
                "45", 35.0, 5.5, 960.0, hollow_ratio=1.0
            )

    def test_rejects_incorrect_keyway_allowance_band(self):
        with self.assertRaises(ValueError):
            calculate_preliminary_shaft_diameter(
                "45", 45.0, 1.0, 1500.0,
                keyway_count=1, keyway_allowance_percent=4.0
            )


if __name__ == "__main__":
    unittest.main()
