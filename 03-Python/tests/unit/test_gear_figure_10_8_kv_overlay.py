"""Source-overlay and structure checks for Figure 10-8 KV estimates."""
import csv
import json
import unittest
from pathlib import Path

ROOT = next(parent for parent in Path(__file__).resolve().parents
            if (parent / "07-Mechanical-Knowledge").is_dir())
DATA = ROOT / "07-Mechanical-Knowledge" / "03-公式数据库"
CSV_PATH = DATA / "齿轮图10-8_KV第二轮目视复核.csv"
META_PATH = DATA / "齿轮图10-8_KV源图叠加复核_v1.json"


class Figure1008KVOverlayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.meta = json.loads(META_PATH.read_text(encoding="utf-8"))
        with CSV_PATH.open(encoding="utf-8-sig", newline="") as stream:
            cls.rows = list(csv.DictReader(stream))

    def test_source_page_and_crop_provenance(self):
        self.assertEqual(self.meta["source_printed_page"], 207)
        self.assertEqual(self.meta["source_pdf_page"], 210)
        self.assertEqual(len(self.meta["source_pdf_sha256"]), 64)
        self.assertEqual(len(self.meta["page_raster"]["sha256"]), 64)
        self.assertEqual(len(self.meta["crop"]["review_raster_sha256"]), 64)
        self.assertEqual(self.meta["crop"]["width_px"], 800)
        self.assertEqual(self.meta["crop"]["height_px"], 520)

    def test_all_seven_curve_groups_and_forty_nine_points_are_present(self):
        self.assertEqual(len(self.rows), 49)
        self.assertEqual(
            {int(row["curve_C"]) for row in self.rows},
            {6, 7, 8, 9, 10, 11, 12},
        )
        self.assertEqual({row["figure_id"] for row in self.rows}, {"图10-8"})
        self.assertEqual({row["printed_page"] for row in self.rows}, {"207"})
        self.assertEqual({row["pdf_page"] for row in self.rows}, {"210"})
        self.assertTrue(all("估读" in row["verification_status"] for row in self.rows))

    def test_each_curve_is_monotonic_and_starts_at_one(self):
        for grade in range(6, 13):
            curve = sorted(
                (row for row in self.rows if int(row["curve_C"]) == grade),
                key=lambda row: float(row["pitch_line_velocity_m_s"]),
            )
            self.assertEqual(float(curve[0]["dynamic_factor_KV"]), 1.0)
            velocities = [float(row["pitch_line_velocity_m_s"]) for row in curve]
            factors = [float(row["dynamic_factor_KV"]) for row in curve]
            self.assertTrue(all(a < b for a, b in zip(velocities, velocities[1:])))
            self.assertTrue(all(a < b for a, b in zip(factors, factors[1:])))

    def test_overlay_pass_does_not_release_hatched_region_or_estimates(self):
        self.assertEqual(
            self.meta["overall_status"],
            "source_overlay_visual_review_passed_estimate_only_not_design_release",
        )
        self.assertIn("not a deterministic KV curve", " ".join(self.meta["limits"]))
        self.assertIn("visual_overlay_passed_all_7_curve_groups",
                      self.meta["overlay_review"]["review_status"])


if __name__ == "__main__":
    unittest.main()
