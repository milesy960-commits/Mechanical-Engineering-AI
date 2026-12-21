import copy
import json
import unittest
from pathlib import Path

from mechcalc.verification import verify_design


class TestShaftVerification(unittest.TestCase):
    def setUp(self):
        path = Path(__file__).resolve().parents[2] / "examples/verification-shaft-textbook.json"
        self.document = json.loads(path.read_text(encoding="utf-8"))

    def check(self, index, change):
        item = copy.deepcopy(self.document["checks"][index])
        change(item)
        return verify_design({"checks": [item]}, tolerance_percent=99)["items"][0]

    def test_textbook(self):
        result = verify_design(self.document)
        self.assertEqual(result["overall"], "整体通过")
        a, b = result["items"]
        self.assertAlmostEqual(a["minimum_required"], 52.08, delta=.02)
        self.assertEqual(b["allowable_bending_stress_mpa"], 60)
        self.assertAlmostEqual(b["equivalent_stress_mpa"], 18.56 * .1 / (3.141592653589793/32), delta=.02)
        self.assertAlmostEqual(b["minimum_required"], 47.63, delta=.1)

    def test_undersized_each(self):
        for i, diameter in ((0, 50), (1, 40)):
            with self.subTest(i=i):
                row = self.check(i, lambda x: x["submitted"].update(diameter_mm=diameter))
                self.assertEqual(row["status"], "不满足")
                self.assertTrue(row["safety_risk"])
                self.assertLess(row["margin_percent"], 0)

    def test_exact_minimum_each(self):
        for i in (0, 1):
            d = self.check(i, lambda x: None)["minimum_required"]
            self.assertEqual(self.check(i, lambda x: x["submitted"].update(diameter_mm=d))["status"], "满足")

    def test_missing_data_each(self):
        for i in (0, 1):
            self.assertEqual(self.check(i, lambda x: x["inputs"].pop("selection_basis"))["status"], "无法核验")

    def test_wrong_units_each(self):
        for i in (0, 1):
            def change(x):
                x["submitted"] = {"diameter_m": .055}
            self.assertEqual(self.check(i, change)["status"], "无法核验")

    def test_outside_domain_each(self):
        self.assertEqual(self.check(0, lambda x: x["inputs"].update(coefficient_value=200))["status"], "无法核验")
        self.assertEqual(self.check(1, lambda x: x["inputs"].update(section_model="hollow"))["status"], "无法核验")

    def test_keyway_allowance(self):
        row = self.check(0, lambda x: x["inputs"].update(keyway_count=1, keyway_allowance_percent=5))
        self.assertAlmostEqual(row["minimum_required"], 52.08*1.05, delta=.02)

    def test_estimate_blocks_overall(self):
        for i in (0, 1):
            item = self.document["checks"][i]
            item["source_quality"] = "estimate_only"
            report = verify_design(self.document)
            self.assertEqual(report["overall"], "整体未通过")
            self.assertEqual(report["items"][i]["source_quality"], "估读值")

    def test_provenance_required(self):
        self.assertEqual(self.check(0, lambda x: x.pop("source_quality"))["status"], "无法核验")
        self.assertEqual(self.check(1, lambda x: x["inputs"].update(selection_basis="估读值"))["status"], "无法核验")

    def test_allowable_shear_basis(self):
        row = self.check(0, lambda x: x["inputs"].update(sizing_basis="table_allowable_shear_mpa", coefficient_value=25))
        self.assertEqual(row["status"], "不满足")
        self.assertEqual(row["allowable_torsional_shear_mpa"], 25)
