import unittest

from mechcalc.machine_elements.shaft_notches import (
    select_external_spline_effective_stress_concentration,
    select_shaft_keyway_effective_stress_concentration,
)


class TestShaftNotchCoefficientTables(unittest.TestCase):
    def test_keyway_bending_table_3_4(self):
        result = select_shaft_keyway_effective_stress_concentration(
            "bending", 750.0
        )
        self.assertEqual(result.coefficient, 1.75)
        self.assertEqual(result.table_id, "附表3-4")
        self.assertEqual(result.printed_page, 45)

    def test_keyway_torsion_table_3_4(self):
        result = select_shaft_keyway_effective_stress_concentration(
            "torsion", 900.0
        )
        self.assertEqual(result.coefficient, 1.80)

    def test_keyway_missing_cell_is_not_interpolated(self):
        with self.assertRaises(ValueError):
            select_shaft_keyway_effective_stress_concentration(
                "bending", 600.0
            )

    def test_external_spline_bending_table_3_5(self):
        result = select_external_spline_effective_stress_concentration(
            "bending", 800.0
        )
        self.assertEqual(result.coefficient, 1.65)
        self.assertEqual(result.table_id, "附表3-5")

    def test_external_spline_torsion_tooth_form_variants(self):
        rectangular = select_external_spline_effective_stress_concentration(
            "torsion", 800.0, spline_tooth_form="rectangular"
        )
        involute = select_external_spline_effective_stress_concentration(
            "torsion", 800.0, spline_tooth_form="involute"
        )
        self.assertEqual(rectangular.coefficient, 2.55)
        self.assertEqual(involute.coefficient, 1.52)

    def test_rejects_unknown_modes_forms_and_missing_strength_columns(self):
        with self.assertRaises(ValueError):
            select_shaft_keyway_effective_stress_concentration("axial", 500.0)
        with self.assertRaises(ValueError):
            select_external_spline_effective_stress_concentration(
                "torsion", 800.0, spline_tooth_form="unknown"
            )
        with self.assertRaises(ValueError):
            select_external_spline_effective_stress_concentration(
                "bending", 750.0
            )


if __name__ == "__main__":
    unittest.main()
