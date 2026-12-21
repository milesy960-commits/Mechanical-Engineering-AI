"""Textbook-derived fixtures; deliberate mutations test rejection, not new benchmarks."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from mechcalc.verification import verify_design

ROOT = Path(__file__).resolve().parents[2]
GOOD = ROOT / "examples" / "verification-textbook-pass.json"
BAD = ROOT / "examples" / "verification-textbook-fail.json"


def read(path=GOOD):
    return json.loads(path.read_text(encoding="utf-8"))


class VerificationTests(unittest.TestCase):
    def test_textbook_pass(self):
        report = verify_design(read())
        self.assertEqual(report["overall"], "整体通过")
        self.assertEqual([x["status"] for x in report["items"]], ["一致"] * 9 + ["满足"])
        self.assertAlmostEqual(report["items"][0]["calculated"], 108.3, delta=0.05)
        self.assertAlmostEqual(report["items"][1]["calculated"], 11, delta=0.01)
        self.assertAlmostEqual(report["items"][2]["calculated"], 970, delta=0.5)
        self.assertEqual(report["items"][3]["calculated"], 3.2)
        self.assertEqual(report["items"][4]["calculated"], 147)
        self.assertAlmostEqual(report["items"][5]["calculated"], 7.2)
        self.assertEqual(report["items"][6]["calculated"], 72.5)
        self.assertAlmostEqual(report["items"][7]["calculated"], 948.4, delta=0.05)
        self.assertEqual(report["items"][8]["calculated"], 20)
        key = report["items"][-1]
        self.assertAlmostEqual(key["compressive_stress_mpa"], 99.8, places=1)
        self.assertAlmostEqual(key["minimum_required"], 83.49206349, places=6)
        self.assertGreater(key["margin_percent"], 0)

    def test_textbook_initial_single_key_fails(self):
        report = verify_design(read(BAD))
        row = report["items"][0]
        self.assertEqual(report["overall"], "整体未通过")
        self.assertEqual(row["status"], "不满足")
        self.assertAlmostEqual(row["compressive_stress_mpa"], 149.7, places=1)
        self.assertAlmostEqual(row["minimum_required"], 115.238095238, places=6)
        self.assertLess(row["margin_percent"], 0)

    def test_wrong_center_identifies_item(self):
        data = read()
        data["checks"][4]["submitted"]["center_distance_mm"] *= 1.1
        report = verify_design(data)
        self.assertEqual(report["overall"], "整体未通过")
        row = report["items"][4]
        self.assertEqual(row["id"], "example10-1-center")
        self.assertEqual(row["status"], "不一致")
        self.assertAlmostEqual(row["difference_percent"], 10)

    def test_stage_wrong_power_does_not_change_other_recomputed_values(self):
        data = read()
        data["checks"][5]["submitted"]["power_kw"] *= 2
        report = verify_design(data)
        self.assertEqual(report["overall"], "整体未通过")
        self.assertEqual([x["status"] for x in report["items"][5:8]], ["不一致", "一致", "一致"])

    def test_stage_missing_efficiency_and_invalid_efficiency(self):
        data = read()
        data["checks"][5]["inputs"]["efficiency"] *= 2
        report = verify_design(data)
        self.assertEqual(report["items"][5]["status"], "无法核验")
        del data["checks"][5]["inputs"]["efficiency"]
        self.assertEqual(verify_design(data)["items"][5]["status"], "无法核验")

    def test_stage_missing_submitted_value_reports_individual_field(self):
        data = read()
        del data["checks"][5]["submitted"]["speed_rpm"]
        report = verify_design(data)
        self.assertEqual([x["status"] for x in report["items"][5:8]], ["一致", "无法核验", "一致"])
        self.assertEqual(report["items"][6]["field"], "speed_rpm")
        self.assertEqual(report["overall"], "整体未通过")

    def test_tolerance_override(self):
        data = read()
        self.assertEqual(verify_design(data, tolerance_percent=0)["items"][0]["status"], "不一致")
        self.assertEqual(verify_design(data, tolerance_percent=0.1)["items"][0]["status"], "一致")

    def test_missing_source_or_input_blocks_overall(self):
        for field in ("allowable_basis", "torque_nm", "hub_length_mm"):
            with self.subTest(field=field):
                data = read()
                del data["checks"][-1]["inputs"][field]
                report = verify_design(data)
                self.assertEqual(report["items"][-1]["status"], "无法核验")
                self.assertEqual(report["overall"], "整体未通过")

    def test_invalid_allowable_blocked(self):
        data = read()
        data["checks"][-1]["inputs"]["allowable_pressure_mpa"] *= 10
        self.assertEqual(verify_design(data)["items"][-1]["status"], "无法核验")

    def test_wrong_geometry_and_units(self):
        for field, value in (("geometry", "helical"), ("pinion_teeth", 35.1), ("module_mm", -2), ("module_mm", True)):
            data = read()
            data["checks"][4]["inputs"][field] = value
            self.assertEqual(verify_design(data)["items"][4]["status"], "无法核验")
        data = read()
        data["checks"][0]["inputs"]["speed_rad_s"] = data["checks"][0]["inputs"].pop("speed_rpm")
        self.assertEqual(verify_design(data)["items"][0]["status"], "无法核验")

    def test_missing_submission_or_nonfinite(self):
        for value in (None, float("nan"), float("inf"), True):
            data = read()
            data["checks"][0]["submitted"]["torque_nm"] = value
            self.assertEqual(verify_design(data)["items"][0]["status"], "无法核验")
        data = read()
        data["checks"][0]["submitted"] = {}
        self.assertEqual(verify_design(data)["items"][0]["status"], "无法核验")

    def test_tolerance_never_waives_strength(self):
        self.assertEqual(verify_design(read(BAD), tolerance_percent=99)["overall"], "整体未通过")

    def test_key_hub_limit_separate_from_strength(self):
        data = read()
        data["checks"][-1]["submitted"]["nominal_length_mm"] *= 2
        report = verify_design(data)
        self.assertEqual(report["items"][-2]["status"], "满足")
        self.assertEqual(report["items"][-1]["status"], "不满足")
        self.assertEqual(report["overall"], "整体未通过")

    def test_unsupported_and_duplicate_checks(self):
        data = read()
        data["checks"][0]["kind"] = "bearing_life"
        data["checks"].append(copy.deepcopy(data["checks"][1]))
        result = verify_design(data)
        self.assertEqual(result["items"][0]["status"], "无法核验")
        self.assertEqual(result["items"][-1]["status"], "无法核验")
        self.assertEqual(result["overall"], "整体未通过")

    def test_invalid_request_and_tolerance(self):
        for tolerance in (-1, 100, float("nan"), True):
            with self.assertRaises(ValueError):
                verify_design(read(), tolerance_percent=tolerance)
        with self.assertRaises(ValueError):
            verify_design({"checks": []})

    def test_cli_pass_and_fail_reports_and_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "report.json"
            for example, code in ((GOOD, 0), (BAD, 1)):
                proc = subprocess.run([sys.executable, "-m", "mechcalc.verify", str(example),
                                       "--output", str(output)], capture_output=True)
                self.assertEqual(proc.returncode, code, proc.stderr)
                report = json.loads(output.read_text(encoding="utf-8"))
                self.assertEqual(report["overall"], "整体通过" if code == 0 else "整体未通过")
                self.assertEqual(json.loads(proc.stdout)["overall"], report["overall"])

    def test_cli_rejects_input_overwrite_and_duplicate_json_keys(self):
        proc = subprocess.run([sys.executable, "-m", "mechcalc.verify", str(GOOD),
                               "--output", str(GOOD)], capture_output=True)
        self.assertEqual(proc.returncode, 2)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "duplicate.json"
            path.write_text('{"checks":[],"checks":[]}', encoding="utf-8")
            proc = subprocess.run([sys.executable, "-m", "mechcalc.verify", str(path)], capture_output=True)
            self.assertEqual(proc.returncode, 2)


if __name__ == "__main__":
    unittest.main()
