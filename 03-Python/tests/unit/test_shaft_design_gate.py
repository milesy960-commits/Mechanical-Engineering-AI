import json
from pathlib import Path
import unittest

from mechcalc.shaft_design_gate import calculate

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "shaft-design"


def fixture(name):
    return json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))


class ShaftDesignGateTests(unittest.TestCase):
    def test_textbook_stops_at_missing_structure(self):
        report = calculate(fixture("textbook-c"))
        self.assertEqual(report["status"], "structure_pending")
        self.assertIn("C.length_mm: value and dimension source required", report["missing"])
        section = report["dimensions"][0]
        self.assertAlmostEqual(section["torsion"]["adjusted_minimum_diameter_mm"], 52.07634, places=4)
        self.assertAlmostEqual(section["bending"]["stress_mpa"], 18.903, delta=0.02)
        self.assertFalse(report["cad_called"])

    def test_rejections(self):
        for name, failures in (("reject-40", {"torsion_minimum_diameter", "nominal_bending_torsion"}),
                               ("reject-bending-55", {"nominal_bending_torsion"})):
            with self.subTest(name=name):
                report = calculate(fixture(name))
                self.assertEqual(report["status"], "rejected")
                self.assertFalse(report["cad_called"])
                self.assertEqual({row["check"] for row in report["failures"]}, failures)
        self.assertAlmostEqual(report["dimensions"][0]["bending"]["stress_mpa"], 65.41879, places=4)

    def test_alpha_cannot_be_defaulted_or_contradict_load_nature(self):
        data = fixture("textbook-c")
        data["torque"]["alpha"] = 1.0
        with self.assertRaisesRegex(ValueError, "disagrees"):
            calculate(data)
        del data["torque"]["alpha"]
        with self.assertRaises(KeyError):
            calculate(data)

    def test_keyway_and_point_load(self):
        keyed = calculate(fixture("keyway-allowance"))
        self.assertEqual(keyed["required_drawing_notice"], "键槽未建模，不用于制造")
        section = keyed["dimensions"][0]
        self.assertAlmostEqual(section["torsion"]["adjusted_minimum_diameter_mm"], 54.68016, places=4)
        self.assertIn("未扣除键槽", section["section_modulus_basis"])
        point = calculate(fixture("point-load"))
        self.assertEqual(point["status"], "calculation_passed")
        self.assertFalse(point["cad_called"])
        self.assertAlmostEqual(point["dimensions"][0]["M_nm"], 900)
        self.assertAlmostEqual(point["reactions"]["reaction_a_y_n"], 1800)
