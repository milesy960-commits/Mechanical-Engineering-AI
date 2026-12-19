"""Independent pixel-centerline estimate checks for textbook Figure 10-13.

These tests verify reproducibility of the recorded image-coordinate transform
and line fits. They do not certify the manual axis anchors or release values.
"""
import csv
import json
import math
import unittest
from pathlib import Path


ROOT = next(
    parent for parent in Path(__file__).resolve().parents
    if (parent / "07-Mechanical-Knowledge").is_dir()
)
DATA = ROOT / "07-Mechanical-Knowledge" / "03-公式数据库"
CSV_PATH = DATA / "齿轮图10-13_KFbeta独立中心线追踪估读_v1.csv"
META_PATH = DATA / "齿轮图10-13_独立中心线追踪方法与标定_v1.json"


def interpolate(value, anchors):
    for (v0, p0), (v1, p1) in zip(anchors, anchors[1:]):
        if v0 <= value <= v1:
            return p0 + (value - v0) * (p1 - p0) / (v1 - v0)
    raise ValueError("value outside anchors")


def inverse(pixel, anchors):
    for (v0, p0), (v1, p1) in zip(anchors, anchors[1:]):
        if p0 <= pixel <= p1:
            return v0 + (pixel - p0) * (v1 - v0) / (p1 - p0)
    raise ValueError("pixel outside anchors")


class Figure1013IndependentCenterlineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.meta = json.loads(META_PATH.read_text(encoding="utf-8"))
        with CSV_PATH.open(encoding="utf-8-sig", newline="") as stream:
            cls.rows = list(csv.DictReader(stream))

    def test_source_hash_crop_and_printed_page_provenance(self):
        self.assertEqual(self.meta["source_printed_page"], 210)
        self.assertEqual(self.meta["source_pdf_page"], 213)
        self.assertEqual(len(self.meta["source_pdf_sha256"]), 64)
        self.assertEqual(len(self.meta["page_raster"]["sha256"]), 64)
        self.assertEqual(len(self.meta["crop"]["sha256"]), 64)
        self.assertEqual(self.meta["crop"]["width_px"], 850)
        self.assertEqual(self.meta["crop"]["height_px"], 1020)

    def test_five_curve_groups_and_53_points_are_present(self):
        self.assertEqual(len(self.rows), 53)
        self.assertEqual(
            {row["b_over_h"] for row in self.rows},
            {"3", "4", "6", "12", "inf"},
        )
        for row in self.rows:
            self.assertEqual(row["source_printed_page"], "210")
            self.assertEqual(row["source_pdf_page"], "213")
            self.assertEqual(
                row["verification_status"],
                "linear_fit_diagnostic_not_curve_trace_not_design_release",
            )

    def test_centerline_coordinates_reproduce_declared_axis_values(self):
        x_anchors = self.meta["axis_calibration"]["x"]["anchors_page_px"]
        y_anchors = self.meta["axis_calibration"]["y"]["anchors_page_px"]
        for row in self.rows:
            kf = float(row["KFbeta_sample"])
            kh = float(row["KHbeta_centerline_estimate"])
            xp = float(row["pixel_x_fixed_crop"]) + 700
            yp = float(row["pixel_y_fixed_crop"]) + 480
            self.assertAlmostEqual(interpolate(kf, x_anchors), xp, delta=0.02)
            self.assertAlmostEqual(inverse(yp, y_anchors), kh, delta=0.0001)

    def test_rejected_global_line_fit_is_kept_as_non_release_method_audit(self):
        path = DATA / "齿轮图10-13_线性拟合与既有估读差值诊断.csv"
        with path.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), 53)
        self.assertTrue(all(row["release_status"] == "not_for_release" for row in rows))
        max_delta = max(abs(float(row["delta_linear_minus_prior"])) for row in rows)
        self.assertGreater(max_delta, 1.0)  # Method mismatch only; not a source-curve error estimate.
        flagged = [row for row in rows if row["review_flag"].startswith("high_x")]
        self.assertTrue(flagged)

    def test_recorded_line_fits_reproduce_all_pixel_y_coordinates(self):
        fits = self.meta["extraction"]["fit_coefficients"]
        for row in self.rows:
            fit = fits[row["b_over_h"]]
            xp = float(row["pixel_x_fixed_crop"])
            yp = float(row["pixel_y_fixed_crop"])
            expected = fit["slope"] * xp + fit["intercept_crop"]
            self.assertAlmostEqual(yp, expected, delta=0.02)
            self.assertGreater(float(row["centerline_fit_RMS_px"]), 0.0)

    def test_curve_samples_are_monotonic_and_uncertainty_is_positive(self):
        for group in ("3", "4", "6", "12", "inf"):
            curve = sorted(
                (row for row in self.rows if row["b_over_h"] == group),
                key=lambda row: float(row["KFbeta_sample"]),
            )
            kf = [float(row["KFbeta_sample"]) for row in curve]
            kh = [float(row["KHbeta_centerline_estimate"]) for row in curve]
            self.assertTrue(all(a < b for a, b in zip(kf, kf[1:])))
            self.assertTrue(all(a < b for a, b in zip(kh, kh[1:])))
            for row in curve:
                self.assertGreater(float(row["KHbeta_uncertainty"]), 0)
                self.assertGreater(float(row["KFbeta_uncertainty"]), 0)
                self.assertTrue(math.isfinite(float(row["KHbeta_uncertainty"])))
                self.assertTrue(math.isfinite(float(row["KFbeta_uncertainty"])))


if __name__ == "__main__":
    unittest.main()
