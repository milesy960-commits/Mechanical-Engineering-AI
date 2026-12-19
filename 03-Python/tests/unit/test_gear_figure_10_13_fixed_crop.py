"""Validate the fixed-crop reprojection asset for textbook Figure 10-13.

This protects provenance and coordinate-transform consistency. It does not
certify the manual numeric curve estimates or promote them to design-release.
"""
import csv
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "07-Mechanical-Knowledge" / "03-公式数据库"


def interpolate(anchors, value):
    for (v0, p0), (v1, p1) in zip(anchors, anchors[1:]):
        if v0 <= value <= v1:
            return p0 + (value - v0) * (p1 - p0) / (v1 - v0)
    raise ValueError("value outside calibration anchors")


class Figure1013FixedCropTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.metadata = json.loads(
            (DATA / "齿轮图10-13_固定裁切与坐标标定_v1.json").read_text(
                encoding="utf-8"
            )
        )
        with (DATA / "齿轮图10-13_KFbeta固定裁切坐标重投影.csv").open(
            encoding="utf-8-sig", newline=""
        ) as stream:
            cls.rows = list(csv.DictReader(stream))

    def test_source_provenance_and_crop_dimensions_are_recorded(self):
        self.assertEqual(self.metadata["source_printed_page"], 210)
        self.assertEqual(self.metadata["source_pdf_page"], 213)
        self.assertEqual(self.metadata["render"]["dpi"], 240)
        self.assertEqual(self.metadata["crop"]["size_px"], [720, 840])
        self.assertEqual(len(self.metadata["source_pdf_sha256"]), 64)
        self.assertEqual(len(self.metadata["crop"]["sha256"]), 64)

    def test_axis_calibrations_are_strictly_monotonic_and_in_range(self):
        for axis_name in ("x", "y"):
            anchors = self.metadata["axes"][axis_name]["anchors_crop_px"]
            self.assertGreaterEqual(len(anchors), 2)
            self.assertTrue(
                all(a[0] < b[0] and a[1] < b[1]
                    for a, b in zip(anchors, anchors[1:])),
                axis_name,
            )
            max_pixel = self.metadata["crop"]["size_px"][0 if axis_name == "x" else 1]
            self.assertTrue(all(0 <= point[1] <= max_pixel for point in anchors))

    def test_all_53_points_are_reprojected_with_correct_curve_groups(self):
        self.assertEqual(len(self.rows), 53)
        self.assertEqual(
            {row["b_over_h"] for row in self.rows},
            {"3", "4", "6", "12", "inf"},
        )
        for row in self.rows:
            self.assertEqual(row["source_printed_page"], "210")
            self.assertEqual(row["source_pdf_page"], "213")
            self.assertIn("not_design_release", row["verification_status"])
            self.assertIn("not_independent_redigitization", row["coordinate_status"])
            self.assertGreaterEqual(float(row["pixel_x_fixed_crop"]), 0)
            self.assertLessEqual(float(row["pixel_x_fixed_crop"]), 720)
            self.assertGreaterEqual(float(row["pixel_y_fixed_crop"]), 0)
            self.assertLessEqual(float(row["pixel_y_fixed_crop"]), 840)

    def test_reprojected_pixels_match_recorded_piecewise_axis_anchors(self):
        x_anchors = self.metadata["axes"]["x"]["anchors_crop_px"]
        y_anchors = self.metadata["axes"]["y"]["anchors_crop_px"]
        for row in self.rows:
            x_expected = interpolate(x_anchors, float(row["KFbeta_sample"]))
            y_expected = interpolate(y_anchors, float(row["KHbeta_estimate"]))
            self.assertAlmostEqual(
                float(row["pixel_x_fixed_crop"]), x_expected, places=2
            )
            self.assertAlmostEqual(
                float(row["pixel_y_fixed_crop"]), y_expected, places=2
            )

    def test_each_curve_is_monotonic_and_remains_estimate_only(self):
        for ratio in ("3", "4", "6", "12", "inf"):
            rows = [row for row in self.rows if row["b_over_h"] == ratio]
            rows.sort(key=lambda row: float(row["KFbeta_sample"]))
            x = [float(row["KFbeta_sample"]) for row in rows]
            y = [float(row["KHbeta_estimate"]) for row in rows]
            self.assertTrue(all(a < b for a, b in zip(x, x[1:])), ratio)
            self.assertTrue(all(a < b for a, b in zip(y, y[1:])), ratio)
            self.assertTrue(
                all("not_design_release" in row["verification_status"] for row in rows),
                ratio,
            )


if __name__ == "__main__":
    unittest.main()
