"""Source-data and lookup tests for textbook Table 10-3."""
import csv
import unittest
from pathlib import Path

from mechcalc.machine_elements.spur_gear_strength import (
    select_spur_gear_transverse_load_distribution_factor,
    select_straight_bevel_gear_transverse_load_distribution_factor,
)

ROOT = next(parent for parent in Path(__file__).resolve().parents
            if (parent / "07-Mechanical-Knowledge").is_dir())
DATA = ROOT / "07-Mechanical-Knowledge" / "03-公式数据库"
TABLE = DATA / "齿轮齿间载荷分配系数表10-3_KHalpha_KFalpha.csv"
BEVEL_RULE = DATA / "齿轮表10-3_直齿锥齿轮简化方法文字规则.csv"


def load(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


class GearTable103SourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = load(TABLE)
        cls.bevel_rules = load(BEVEL_RULE)

    def test_source_table_has_sixteen_exact_and_four_lower_bound_rows(self):
        self.assertEqual(len(self.rows), 20)
        exact = [row for row in self.rows if row["is_lower_bound"].lower() == "false"]
        lower = [row for row in self.rows if row["is_lower_bound"].lower() == "true"]
        self.assertEqual(len(exact), 16)
        self.assertEqual(len(lower), 4)
        self.assertTrue(all(row["printed_page"] == "207" for row in self.rows))
        self.assertTrue(all(row["pdf_page"] == "210" for row in self.rows))
        self.assertTrue(all(row["table_id"] == "表10-3" for row in self.rows))

    def test_every_exact_table_cell_matches_the_calculation_lookup(self):
        for row in self.rows:
            if row["is_lower_bound"].lower() == "true":
                continue
            result = select_spur_gear_transverse_load_distribution_factor(
                row["tooth_surface_class"],
                int(row["precision_grade_number_condition"]),
                100.0,
                gear_type=row["gear_type"],
            )
            self.assertEqual(result.KHalpha, float(row["KHalpha"]))
            self.assertEqual(result.KFalpha, float(row["KFalpha"]))
            self.assertFalse(result.is_lower_bound)
            self.assertEqual(result.table_id, "表10-3")
            self.assertEqual(result.printed_page, 207)
            self.assertEqual(result.pdf_page, 210)

    def test_low_load_rows_are_lower_bounds_and_precision_scope_is_enforced(self):
        expected = {("hard", "spur"): 1.2, ("soft", "spur"): 1.2,
                    ("hard", "helical"): 1.4, ("soft", "helical"): 1.4}
        for (hardness, gear), value in expected.items():
            result = select_spur_gear_transverse_load_distribution_factor(
                hardness, 5, 99.0, gear_type=gear
            )
            self.assertEqual(result.KHalpha, value)
            self.assertEqual(result.KFalpha, value)
            self.assertTrue(result.is_lower_bound)
        with self.assertRaisesRegex(ValueError, "grade 5 or lower precision"):
            select_spur_gear_transverse_load_distribution_factor("hard", 4, 99.0)
        with self.assertRaisesRegex(ValueError, "grade 5 or lower precision"):
            select_spur_gear_transverse_load_distribution_factor(
                "soft", 4, 99.0, gear_type="helical"
            )

    def test_straight_bevel_text_rule_is_not_misclassified_as_spur_rule(self):
        self.assertEqual(len(self.bevel_rules), 1)
        row = self.bevel_rules[0]
        self.assertEqual(row["gear_type"], "straight_bevel")
        self.assertEqual(row["KHalpha"], "1.0")
        self.assertEqual(row["KFalpha"], "1.0")
        self.assertIn("not straight cylindrical spur gears", row["notes"])
        result = select_straight_bevel_gear_transverse_load_distribution_factor()
        self.assertEqual(result.KHalpha, 1.0)
        self.assertEqual(result.KFalpha, 1.0)
        self.assertEqual(result.printed_page, 207)
        self.assertEqual(result.pdf_page, 210)
        self.assertIn("not a rule for straight cylindrical spur gears", result.notes)


if __name__ == "__main__":
    unittest.main()
