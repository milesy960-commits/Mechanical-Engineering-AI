import json
from pathlib import Path
import unittest

from mechcalc.shaft_design_gate import cad_payload, calculate

EXAMPLE = Path(__file__).resolve().parents[3] / "08-Projects" / "D002-API\u95ed\u73af" / "design-gate" / "example-15-1"


def load(name):
    return json.loads((EXAMPLE / name).read_text(encoding="utf-8"))


class WholeShaftDesignTests(unittest.TestCase):
    def test_textbook_couple_and_free_ends(self):
        report = calculate(load("input.json"))
        ref = load("textbook-reference.json")
        self.assertEqual(report["status"], "calculation_passed")
        self.assertFalse(report["cad_called"])
        for side in ("left", "right"):
            sample = next(item for item in report["moment_samples"]
                          if item["side"] == side and abs(item["x_mm"] - ref["x_mm"]) < 1e-8)
            for key, expected in ref[side].items():
                self.assertLessEqual(abs(sample[key] - expected) * 1000, ref["moment_tolerance_nmm"])
        for key, expected in ref["reactions"].items():
            self.assertAlmostEqual(report["reactions"][key], expected, delta=ref["reaction_tolerance_n"])
        first, last = report["dimensions"][0], report["dimensions"][-1]
        self.assertEqual(first["M_nm"], 0)
        self.assertAlmostEqual(last["M_nm"], 11.728214, places=5)
        # Split the last segment at the support; the outboard portion is unloaded in bending.
        data = load("input.json")
        tail = data["segments"][-1]
        inner = dict(tail, id="inner", interval_x_mm=[366, 373],
                     length_mm=dict(tail["length_mm"], value=7))
        outer = dict(tail, id="outer", interval_x_mm=[373, 402],
                     length_mm=dict(tail["length_mm"], value=29))
        data["segments"][-1:] = [inner, outer]
        self.assertAlmostEqual(calculate(data)["dimensions"][-1]["M_nm"], 0, places=9)
        self.assertGreater(first["bending"]["stress_mpa"], 0)
        self.assertGreater(last["bending"]["stress_mpa"], 0)
        self.assertEqual(json.loads(json.dumps(cad_payload(report))), load("shaft.json"))

    def test_unknown_nested_fields_fail(self):
        for parent in ("applied_couples", "point_loads"):
            data = load("input.json")
            data["statics"][parent][0]["misspelled"] = 0
            with self.assertRaisesRegex(ValueError, "unknown fields"):
                calculate(data)

    def test_cad_contract_rejects_failed_check(self):
        data = load("input.json")
        data["segments"][0]["diameter_mm"]["value"] = 40
        with self.assertRaisesRegex(ValueError, "requires a passed calculation"):
            cad_payload(calculate(data))
