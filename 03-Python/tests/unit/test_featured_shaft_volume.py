"""Regression tests for independent featured-shaft volume verification."""
import importlib.util
import json
import math
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "01-SolidWorks" / "verify-featured-shaft-volume.py"
SPEC = importlib.util.spec_from_file_location("verify_featured_shaft_volume", SCRIPT)
volume_check = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(volume_check)


class FeaturedShaftVolumeTests(unittest.TestCase):
    def test_unfeatured_cylinder(self):
        base = {"total_length_mm": 50, "segments": [
            {"start_x_mm": 0, "end_x_mm": 50, "diameter_mm": 20},
        ]}
        features = {key: [] for key in ("shoulder_fillets", "end_chamfers", "keyways", "left_end_holes")}
        self.assertAlmostEqual(volume_check.expected_volume(base, features), 5000 * math.pi)

    def test_full_shaft_and_diameter_change(self):
        example = ROOT / "08-Projects" / "D002-API闭环" / "design-gate" / "example-15-1"

        def read(name):
            return json.loads((example / name).read_text(encoding="utf-8-sig"))

        features = read("model-02-input.json")
        base = read(features["base"])
        actual = read("model-02-final-readback.json")["volume_mm3"]
        expected = volume_check.expected_volume(base, features)
        self.assertLessEqual(abs(actual - expected), 2e-6 * expected)
        base["segments"][-1]["diameter_mm"] -= 1
        changed = volume_check.expected_volume(base, features)
        self.assertGreater(abs(actual - changed), 2e-6 * changed)
