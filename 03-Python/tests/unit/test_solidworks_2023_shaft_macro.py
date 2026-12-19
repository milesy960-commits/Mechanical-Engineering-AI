import json
import math
import tempfile
import unittest
from pathlib import Path

from mechcalc.cad.solidworks_2023_shaft_macro import (
    generate_solidworks_2023_shaft_macro,
    validate_shaft_payload_for_solidworks,
    write_solidworks_2023_shaft_macro,
)
from mechcalc.machine_elements.shaft_geometry import (
    ShaftGeometrySegment,
    create_stepped_shaft_geometry,
)
from mechcalc.machine_elements.shaft_cad_parameters import (
    build_shaft_cad_parameter_payload,
    shaft_cad_payload_to_dict,
)


class TestSolidWorks2023ShaftMacroGenerator(unittest.TestCase):
    def setUp(self):
        geometry = create_stepped_shaft_geometry([
            ShaftGeometrySegment(0.0, 0.03, 0.025),
            ShaftGeometrySegment(0.03, 0.065, 0.03),
            ShaftGeometrySegment(0.065, 0.115, 0.04),
            ShaftGeometrySegment(0.115, 0.15, 0.03),
            ShaftGeometrySegment(0.15, 0.18, 0.025),
        ])
        self.payload = shaft_cad_payload_to_dict(
            build_shaft_cad_parameter_payload(geometry)
        )

    def test_validates_and_generates_five_step_revolve_macro(self):
        validate_shaft_payload_for_solidworks(self.payload)
        macro = generate_solidworks_2023_shaft_macro(
            self.payload, r"C:\\MEAI\\shaft.SLDPRT"
        )
        self.assertIn("FeatureRevolve2", macro)
        self.assertIn("CreateCenterLine", macro)
        self.assertIn("Open a blank SolidWorks part document", macro)
        self.assertIn("swModel.SaveAs3", macro)
        self.assertIn("x(1) = 0", macro)
        self.assertIn("x(13) = 0", macro)
        self.assertIn("141764.368493", str(self.payload["analytic_volume_mm3"]))
        self.assertIn("geometry only", macro.lower())
        self.assertIn("If Not IsArray(vBodies) Then", macro)
        self.assertIn("UBound(vBodies) < LBound(vBodies)", macro)
        self.assertIn("Active part must be blank", macro)
        self.assertIn("Expected exactly one solid body", macro)

    def test_rejects_profile_that_disagrees_with_valid_segments(self):
        payload = json.loads(json.dumps(self.payload))
        payload["revolve_profile_points_mm"][1][1] += 0.25
        with self.assertRaisesRegex(ValueError, "does not match segment geometry"):
            validate_shaft_payload_for_solidworks(payload)

    def test_rejects_wrong_volume_before_generating_macro(self):
        payload = json.loads(json.dumps(self.payload))
        payload["analytic_volume_mm3"] += 10.0
        with self.assertRaisesRegex(ValueError, "analytic_volume_mm3"):
            generate_solidworks_2023_shaft_macro(payload, "shaft.SLDPRT")

    def test_rejects_non_contiguous_segments_and_wrong_release_status(self):
        payload = json.loads(json.dumps(self.payload))
        payload["segments"][2]["start_x_mm"] += 0.1
        with self.assertRaisesRegex(ValueError, "contiguous"):
            validate_shaft_payload_for_solidworks(payload)
        payload = json.loads(json.dumps(self.payload))
        payload["release_status"] = "released"
        with self.assertRaisesRegex(ValueError, "release status"):
            validate_shaft_payload_for_solidworks(payload)

    def test_rejects_open_profile_and_missing_output_path(self):
        payload = json.loads(json.dumps(self.payload))
        payload["revolve_profile_points_mm"][-1] = [1.0, 0.0]
        with self.assertRaisesRegex(ValueError, "closed"):
            validate_shaft_payload_for_solidworks(payload)
        with self.assertRaisesRegex(ValueError, "SLDPRT"):
            generate_solidworks_2023_shaft_macro(self.payload, "")

    def test_writes_utf8_macro_without_literal_backslash_n_sequences(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "shaft_macro.bas"
            written = write_solidworks_2023_shaft_macro(
                self.payload, r"C:\\MEAI\\shaft.SLDPRT", target
            )
            content = written.read_text(encoding="utf-8")
            self.assertEqual(written, target)
            self.assertIn("\n", content)
            self.assertNotIn("\\\\n", content)
            self.assertTrue(content.endswith("End Sub\n"))


if __name__ == "__main__":
    unittest.main()
