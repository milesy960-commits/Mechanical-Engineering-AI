import copy
import json
import unittest
from pathlib import Path

from mechcalc.verification import verify_design


class TestBearingVerification(unittest.TestCase):
    def setUp(self):
        path = Path(__file__).resolve().parents[2] / "examples/verification-bearing-textbook.json"
        self.doc = json.loads(path.read_text(encoding="utf-8"))

    def check(self, index=0, change=lambda x: None):
        item = copy.deepcopy(self.doc["checks"][index])
        change(item)
        return verify_design({"checks": [item]}, tolerance_percent=99)["items"][0]

    def test_textbook_pair_candidates(self):
        report = verify_design(self.doc)
        self.assertEqual(report["overall"], "整体未通过")
        good, bad, deep = report["items"]
        self.assertEqual(good["status"], "满足")
        self.assertEqual(bad["status"], "不满足")
        self.assertTrue(bad["safety_risk"])
        self.assertAlmostEqual(good["equivalent_dynamic_load_n"], 14566)
        self.assertAlmostEqual(good["minimum_required"], 58505.76, delta=.02)
        self.assertEqual(good["minimum_required"], bad["minimum_required"])
        self.assertGreater(good["calculated_life_hours"], 36000)
        self.assertLess(bad["calculated_life_hours"], 36000)
        self.assertLess(bad["margin_percent"], 0)
        self.assertGreater(good["margin_percent"], 0)

    def test_textbook_deep_groove(self):
        row = self.check(2)
        self.assertEqual(row["status"], "不满足")
        self.assertAlmostEqual(row["Y"], 1.597, delta=.001)
        # Printed solution rounds Y to 1.597 before calculating P. Recompute
        # the unrounded Table 13-5 interpolation independently and retain it.
        y = 1.6 - (2700/38000 - .07)/(.13-.07)*.2
        p = 1.2*(.56*5500 + y*2700)
        self.assertAlmostEqual(row["equivalent_dynamic_load_n"], p, places=8)
        self.assertAlmostEqual(row["calculated_life_hours"], 1e6/(60*1250)*(61800/p)**3, places=8)
        self.assertLess(abs(row["equivalent_dynamic_load_n"]/8870.28-1), .001)
        self.assertLess(abs(row["calculated_life_hours"]/4509.12-1), .001)

    def test_missing_capacity_or_source(self):
        for key in ("basic_dynamic_capacity_n", "capacity_input_source", "capacity_source_type"):
            with self.subTest(key=key):
                self.assertEqual(self.check(change=lambda x: x["submitted"].pop(key))["status"], "无法核验")

    def test_source_unknown_or_wrong_model(self):
        for source in ("未知", "catalogue 7009AC p.1", "", "7209AC 数据待核验"):
            self.assertEqual(self.check(change=lambda x: x["submitted"].update(capacity_input_source=source))["status"], "无法核验")

    def test_wrong_units(self):
        def change(x):
            x["submitted"]["basic_dynamic_capacity_kn"] = x["submitted"].pop("basic_dynamic_capacity_n")/1000
        self.assertEqual(self.check(change=change)["status"], "无法核验")

    def test_outside_domain(self):
        for update in ({"load_regime": "variable"}, {"reliability_percent": 99}, {"temperature_condition": "high"}, {"load_factor_fd": 3}, {"radial_load_n": 0}):
            with self.subTest(update=update):
                self.assertEqual(self.check(change=lambda x: x["inputs"].update(update))["status"], "无法核验")
        self.assertEqual(self.check(2, lambda x: x["inputs"].update(axial_load_n=1))["status"], "无法核验")

    def test_pair_rating_mismatch(self):
        self.assertEqual(self.check(change=lambda x: x["submitted"].update(rating_arrangement="single"))["status"], "无法核验")

    def test_estimate_blocks(self):
        for change in (lambda x: x.update(source_quality="estimate_only"), lambda x: x["submitted"].update(capacity_input_source="估读值 7209AC")):
            row = self.check(change=change)
            self.assertEqual(row["status"], "无法核验")
            self.assertEqual(row["source_quality"], "估读值")

    def test_equal_capacity(self):
        required = self.check()["minimum_required"]
        # Boundary injection, not an actual catalogue rating.
        row = self.check(change=lambda x: x["submitted"].update(basic_dynamic_capacity_n=required))
        self.assertEqual(row["status"], "满足")
        self.assertEqual(row["margin_percent"], 0)

    def test_positive_only(self):
        self.assertEqual(verify_design({"checks": [self.doc["checks"][0]]})["overall"], "整体通过")
        self.assertEqual(verify_design({"checks": [self.doc["checks"][1]]})["overall"], "整体未通过")

    def test_nonobject_submitted(self):
        self.assertEqual(self.check(change=lambda x: x.update(submitted=[]))["status"], "无法核验")

    def test_paired_low_axial_branch(self):
        # Fault injection on example 13-3 load, to exercise the other published branch.
        row = self.check(change=lambda x: x["inputs"].update(axial_load_n=1000))
        self.assertEqual((row["X"], row["Y"]), (1, .92))
        self.assertEqual(row["equivalent_dynamic_load_n"], 3720)

    def test_unsupported_15_degree_variant(self):
        self.assertEqual(self.check(change=lambda x: x["submitted"].update(bearing_type="70000C_15deg", rating_arrangement="single"))["status"], "无法核验")
