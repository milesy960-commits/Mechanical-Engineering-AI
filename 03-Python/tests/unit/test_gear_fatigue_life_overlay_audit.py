"""Source-overlay audit metadata checks for Chapter 10 fatigue-life traces."""
import json
import unittest
from pathlib import Path

ROOT = next(parent for parent in Path(__file__).resolve().parents
            if (parent / "07-Mechanical-Knowledge").is_dir())
AUDIT = ROOT / "07-Mechanical-Knowledge" / "03-公式数据库" / "齿轮图10-18_10-19源图叠加复核_v1.json"


class GearFatigueLifeOverlayAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(AUDIT.read_text(encoding="utf-8"))

    def test_both_figures_have_matching_source_page_and_crop_hashes(self):
        expected = {
            "图10-18": (218, 221, "e02b0202a9dc724f03ea6c2118c5eef5b4aeabcafb0932d657a704360e0e0b72",
                        "5bd5a16dcfd80a1316dde9db659fb15eb5d564f88e6da65bf9639438cd1addc3"),
            "图10-19": (219, 222, "38c57aab010834babd2ea834c268be538b53308082274d3df50c9718a6b25907",
                        "80ffe1ea266425c54dea709ee2dd13f14acb2232527ac8db1da241fde1d3621c"),
        }
        for figure, (printed, pdf, page_hash, crop_hash) in expected.items():
            row = self.data["figures"][figure]
            self.assertEqual(row["source_printed_page"], printed)
            self.assertEqual(row["source_pdf_page"], pdf)
            self.assertEqual(row["page_raster_sha256"], page_hash)
            self.assertEqual(row["crop_sha256"], crop_hash)
            self.assertEqual(row["sample_points"], 28)
            self.assertEqual(row["curve_groups"], 4)

    def test_overlay_review_passes_but_data_remains_non_release(self):
        self.assertEqual(
            self.data["overall_status"],
            "source_overlay_visual_review_passed_estimate_only_not_design_release",
        )
        self.assertIn("not approved_design_release", self.data["release_gate"])
        for row in self.data["figures"].values():
            self.assertTrue(row["visual_overlay_review"].startswith("passed"))
            self.assertGreater(row["centerline_fit_rms_px"]["max"], 0)
            self.assertGreater(row["nearest_residual_pixel_distance_px"]["max"], 0)
            self.assertTrue(row["caveats"])


if __name__ == "__main__":
    unittest.main()
