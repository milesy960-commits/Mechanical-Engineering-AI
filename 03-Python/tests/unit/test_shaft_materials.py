import unittest

from mechcalc.machine_elements.shaft_materials import (
    select_shaft_allowable_bending_stress,
)


class TestShaftMaterialAllowables(unittest.TestCase):
    def test_45_normalized_selects_table_allowable(self):
        result = select_shaft_allowable_bending_stress(
            "45", "normalizing", 80.0
        )
        self.assertEqual(result.allowable_bending_stress_mpa, 55.0)
        self.assertEqual(result.table_id, "表15-1")
        self.assertEqual(result.printed_page, 378)
        self.assertEqual(result.pdf_page, 381)

    def test_diameter_boundary_uses_exclusive_and_inclusive_ranges(self):
        at_100 = select_shaft_allowable_bending_stress(
            "40Cr", "quenching_and_tempering", 100.0
        )
        above_100 = select_shaft_allowable_bending_stress(
            "40Cr", "quenching_and_tempering", 100.0001
        )
        self.assertEqual(at_100.allowable_bending_stress_mpa, 70.0)
        self.assertEqual(above_100.allowable_bending_stress_mpa, 70.0)
        self.assertEqual(at_100.printed_page, above_100.printed_page)

    def test_materials_with_different_treatments_are_distinct(self):
        normalized = select_shaft_allowable_bending_stress(
            "45", "normalizing", 80.0
        )
        tempered = select_shaft_allowable_bending_stress(
            "45", "quenching_and_tempering", 80.0
        )
        self.assertEqual(normalized.allowable_bending_stress_mpa, 55.0)
        self.assertEqual(tempered.allowable_bending_stress_mpa, 60.0)

    def test_later_table_page_material_range(self):
        result = select_shaft_allowable_bending_stress(
            "38CrMoAlA", "quenching_and_tempering", 120.0
        )
        self.assertEqual(result.allowable_bending_stress_mpa, 75.0)
        self.assertEqual(result.printed_page, 379)
        self.assertEqual(result.pdf_page, 382)

    def test_rejects_material_with_blank_allowable_cell(self):
        with self.assertRaises(ValueError):
            select_shaft_allowable_bending_stress(
                "QT800-2", "as_cast_or_specified", 60.0
            )

    def test_rejects_unlisted_material_treatment_or_diameter(self):
        with self.assertRaises(ValueError):
            select_shaft_allowable_bending_stress(
                "45", "quenching_and_tempering", 250.0
            )
        with self.assertRaises(ValueError):
            select_shaft_allowable_bending_stress(
                "45", "normalizing", 301.0
            )

    def test_rejects_invalid_diameter_and_missing_inputs(self):
        with self.assertRaises(ValueError):
            select_shaft_allowable_bending_stress("45", "normalizing", 0.0)
        with self.assertRaises(ValueError):
            select_shaft_allowable_bending_stress("", "normalizing", 50.0)


if __name__ == "__main__":
    unittest.main()
