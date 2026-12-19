import unittest

from mechcalc.machine_elements.shaft_materials import select_shaft_fatigue_limits
from mechcalc.machine_elements.shaft_fatigue import evaluate_shaft_fatigue_from_table15_1


class TestTable15_1FatigueLimits(unittest.TestCase):
    def test_45_tempered_blank_diameter_selects_source_values(self):
        result = select_shaft_fatigue_limits(
            "45", "quenching_and_tempering", 80.0
        )
        self.assertEqual(result.bending_fatigue_limit_mpa, 275.0)
        self.assertEqual(result.shear_fatigue_limit_mpa, 155.0)
        self.assertEqual(result.table_id, "表15-1")
        self.assertEqual(result.printed_page, 378)
        self.assertEqual(result.pdf_page, 381)

    def test_45_normalized_diameter_ranges_select_distinct_rows(self):
        small = select_shaft_fatigue_limits("45", "normalizing", 100.0)
        large = select_shaft_fatigue_limits("45", "normalizing", 150.0)
        self.assertEqual((small.bending_fatigue_limit_mpa,
                          small.shear_fatigue_limit_mpa), (255.0, 140.0))
        self.assertEqual((large.bending_fatigue_limit_mpa,
                          large.shear_fatigue_limit_mpa), (245.0, 135.0))

    def test_cast_iron_fatigue_limits_are_available_even_if_allowable_bending_is_blank(self):
        result = select_shaft_fatigue_limits(
            "QT600-3", "as_cast_or_specified", 50.0
        )
        self.assertEqual(result.bending_fatigue_limit_mpa, 215.0)
        self.assertEqual(result.shear_fatigue_limit_mpa, 185.0)

    def test_rejects_unknown_material_treatment_or_blank_diameter(self):
        with self.assertRaises(ValueError):
            select_shaft_fatigue_limits("45", "normalizing", 301.0)
        with self.assertRaises(ValueError):
            select_shaft_fatigue_limits("45", "unknown", 50.0)
        with self.assertRaises(ValueError):
            select_shaft_fatigue_limits("45", "normalizing", 0.0)

    def test_table_backed_fatigue_check_preserves_provenance(self):
        result = evaluate_shaft_fatigue_from_table15_1(
            "45", "quenching_and_tempering", 80.0,
            4.86, 0.0, 8.74, 8.74,
            2.80, 1.62, 0.1, 0.05, 1.5
        )
        self.assertEqual(result.material_limits.source_id, "BK-MD11-1to4")
        self.assertEqual(result.fatigue_check.bending_safety_factor, 275.0 / (2.8 * 4.86))
        self.assertTrue(result.fatigue_check.passes)


if __name__ == "__main__":
    unittest.main()
