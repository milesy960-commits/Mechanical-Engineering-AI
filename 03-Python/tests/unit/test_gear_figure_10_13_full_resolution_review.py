"""Independent structural review of the full-resolution Figure 10-13 v3 trace.

Checks curve monotonicity, relative ordering at common KFbeta samples,
coordinate recalculation, provenance, and estimate-only release status.
These checks do not replace human engineering approval.
"""
import csv
import json
import unittest
from pathlib import Path

ROOT = next(parent for parent in Path(__file__).resolve().parents
            if (parent / "07-Mechanical-Knowledge").is_dir())
DATA = ROOT / "07-Mechanical-Knowledge" / "03-公式数据库"
CSV_PATH = DATA / "齿轮图10-13_KFbeta_KHbeta原尺寸中心线复核_v3.csv"
METHOD_PATH = DATA / "齿轮图10-13_原尺寸中心线复核_v3_方法与标定.json"
GROUPS = ("inf", "12", "6", "4", "3")


def load_rows():
    with CSV_PATH.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def pixel_to_value(pixel, anchors):
    for (p0, v0), (p1, v1) in zip(anchors, anchors[1:]):
        if p0 <= pixel <= p1:
            return v0 + (pixel - p0) * (v1 - v0) / (p1 - p0)
    raise ValueError("pixel outside calibration anchors")


class Figure1013FullResolutionReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = load_rows()
        cls.meta = json.loads(METHOD_PATH.read_text(encoding="utf-8"))

    def test_source_pages_hashes_and_fixed_crop_are_complete(self):
        meta = self.meta
        self.assertEqual(meta["source_printed_page"], 210)
        self.assertEqual(meta["source_pdf_page"], 213)
        self.assertEqual(meta["crop_rect_page_px"], [1300, 900, 3100, 3000])
        self.assertEqual(meta["crop_size_px"], [1800, 2100])
        for digest in (meta["crop_sha256"], meta["rgb_sha256"]):
            self.assertEqual(len(digest), 64)
            self.assertTrue(all(ch in "0123456789abcdef" for ch in digest))

    def test_all_67_samples_are_assigned_to_five_expected_curves(self):
        self.assertEqual(len(self.rows), 67)
        self.assertEqual({row["b_over_h"] for row in self.rows}, set(GROUPS))
        counts = {group: sum(row["b_over_h"] == group for row in self.rows)
                  for group in GROUPS}
        self.assertEqual(counts, {"inf": 14, "12": 14, "6": 14, "4": 13, "3": 12})
        self.assertTrue(all(row["source_printed_page"] == "210" for row in self.rows))
        self.assertTrue(all(row["source_pdf_page"] == "213" for row in self.rows))

    def test_each_curve_is_strictly_monotonic_in_both_axes(self):
        for group in GROUPS:
            curve = sorted((row for row in self.rows if row["b_over_h"] == group),
                           key=lambda row: float(row["KFbeta"]))
            x = [float(row["KFbeta"]) for row in curve]
            y = [float(row["KHbeta_estimate"]) for row in curve]
            self.assertTrue(all(a < b for a, b in zip(x, x[1:])), group)
            self.assertTrue(all(a < b for a, b in zip(y, y[1:])), group)

    def test_five_curve_order_is_preserved_at_all_12_common_samples(self):
        curves = {
            group: {row["KFbeta"]: float(row["KHbeta_estimate"])
                    for row in self.rows if row["b_over_h"] == group}
            for group in GROUPS
        }
        common_x = set.intersection(*(set(curves[group]) for group in GROUPS))
        self.assertEqual(len(common_x), 12)
        for x in common_x:
            values = [curves[group][x] for group in GROUPS]
            self.assertTrue(all(a < b for a, b in zip(values, values[1:])), x)

    def test_all_67_pixel_coordinates_reproduce_axis_values(self):
        x_anchors = self.meta["x_pixel_value_anchors"]
        y_anchors = self.meta["y_pixel_value_anchors"]
        for row in self.rows:
            self.assertAlmostEqual(
                pixel_to_value(float(row["pixel_x_full_crop"]), x_anchors),
                float(row["KFbeta"]), delta=0.000001)
            self.assertAlmostEqual(
                pixel_to_value(float(row["pixel_y_full_crop"]), y_anchors),
                float(row["KHbeta_estimate"]), delta=0.000001)

    def test_reading_halfwidths_are_positive_and_all_points_remain_non_release(self):
        for row in self.rows:
            self.assertGreater(float(row["KFbeta_reading_halfwidth"]), 0)
            self.assertGreater(float(row["KHbeta_reading_halfwidth"]), 0)
            self.assertEqual(
                row["verification_status"],
                "full_resolution_strip_center_estimate_not_design_release")

    def test_figure_axes_and_curve_labels_match_textbook_description(self):
        self.assertEqual(self.meta["x_axis"], "KFbeta")
        self.assertEqual(self.meta["y_axis"], "KHbeta")
        self.assertEqual(self.meta["samples"], 67)
        self.assertIn("人工按原图连续线条顺序确认", self.meta["method"])


    def test_independent_rerender_review_keeps_scan_skew_out_of_release_gate(self):
        review = self.meta["independent_rerender_review"]
        self.assertEqual(review["source_pdf_sha256"], self.meta["source_pdf_sha256"]
                         if "source_pdf_sha256" in self.meta else
                         "961199b5931f3f4c09fe6387b295ab814ad7a5a26489eafdc4e54343f686dd00")
        self.assertEqual(review["cross_resolution_overlay"]["sample_count"], 67)
        self.assertEqual(review["cross_resolution_overlay"]["samples_300dpi_within_0_5px_of_grid_suppressed_curve_ink"], 67)
        self.assertEqual(review["cross_resolution_overlay"]["samples_600dpi_within_0_5px_of_grid_suppressed_curve_ink"], 67)
        self.assertGreater(review["grid_geometry_review"]["max_horizontal_gridline_drift_over_plot_width_px"], 3.0)
        self.assertGreater(review["grid_geometry_review"]["max_vertical_gridline_drift_over_plot_height_px"], 4.0)
        self.assertFalse(review["uncertainty_gate"]["current_v3_reading_halfwidths_updated"])
        self.assertFalse(review["uncertainty_gate"]["release_eligible"])


    def test_manual_source_overlay_curve_identity_review_is_explicit_and_non_release(self):
        review = self.meta["curve_identity_visual_review"]
        self.assertEqual(review["status"], "source_overlay_visual_review_passed_external_engineering_approval_pending")
        self.assertEqual(review["sample_count"], 67)
        self.assertEqual(review["curve_count"], 5)
        self.assertEqual(review["curve_labels"], {
            "inf": "b/h=∞", "12": "b/h=12", "6": "b/h=6", "4": "b/h=4", "3": "b/h=3"
        })
        self.assertEqual(review["common_kfbeta_sample_count"], 12)
        self.assertTrue(review["order_preserved_at_all_common_samples"])
        self.assertFalse(review["release_eligible"])


if __name__ == "__main__":
    unittest.main()
