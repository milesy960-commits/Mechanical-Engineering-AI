"""Regression checks for the source-raster Hough trace of Figure 10-13."""
import csv
import json
import unittest
from pathlib import Path


ROOT = next(
    parent for parent in Path(__file__).resolve().parents
    if (parent / "07-Mechanical-Knowledge").is_dir()
)
DATA = ROOT / "07-Mechanical-Knowledge" / "03-公式数据库"
CSV_PATH = DATA / "齿轮图10-13_KFbeta_KHbeta局部Hough非线性中心线_v2.csv"
META_PATH = DATA / "齿轮图10-13_局部Hough非线性中心线_v2_方法与标定.json"


def pixel_to_value(pixel, anchors):
    for (value0, pixel0), (value1, pixel1) in zip(anchors, anchors[1:]):
        if pixel0 <= pixel <= pixel1:
            return value0 + (pixel - pixel0) * (value1 - value0) / (pixel1 - pixel0)
    raise ValueError("pixel outside calibrated source axis")


class Figure1013HoughTraceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.meta = json.loads(META_PATH.read_text(encoding="utf-8"))
        with CSV_PATH.open(encoding="utf-8-sig", newline="") as stream:
            cls.rows = list(csv.DictReader(stream))

    def test_source_pdf_page_raster_and_crop_provenance(self):
        self.assertEqual(self.meta["source_printed_page"], 210)
        self.assertEqual(self.meta["source_pdf_page"], 213)
        self.assertEqual(len(self.meta["source_pdf_sha256"]), 64)
        self.assertEqual(self.meta["page_raster"]["width_px"], 4248)
        self.assertEqual(self.meta["page_raster"]["height_px"], 6006)
        self.assertEqual(len(self.meta["page_raster"]["sha256"]), 64)
        self.assertEqual(self.meta["crop"]["width_px"], 1800)
        self.assertEqual(self.meta["crop"]["height_px"], 2100)
        self.assertEqual(len(self.meta["crop"]["sha256"]), 64)

    def test_five_ordered_curves_have_53_non_release_samples(self):
        self.assertEqual(len(self.rows), 53)
        self.assertEqual(
            {row["b_over_h"] for row in self.rows},
            {"inf", "12", "6", "4", "3"},
        )
        counts = {
            group: sum(row["b_over_h"] == group for row in self.rows)
            for group in ("inf", "12", "6", "4", "3")
        }
        self.assertEqual(counts, {"inf": 11, "12": 11, "6": 11, "4": 10, "3": 10})
        self.assertEqual(
            {row["verification_status"] for row in self.rows},
            {"superseded_coordinate_scale_and_tick_error_not_design_release"},
        )
        self.assertEqual([int(row["sample_id"]) for row in self.rows], list(range(1, 54)))

    def test_axis_calibration_reproduces_all_stored_coordinates(self):
        x_anchors = self.meta["axis_calibration"]["x"]["anchors_crop_px"]
        y_anchors = self.meta["axis_calibration"]["y"]["anchors_crop_px"]
        for row in self.rows:
            self.assertAlmostEqual(
                pixel_to_value(float(row["pixel_x_600dpi_crop"]), x_anchors),
                float(row["KFbeta"]), delta=1e-9,
            )
            self.assertAlmostEqual(
                pixel_to_value(float(row["pixel_y_600dpi_crop"]), y_anchors),
                float(row["KHbeta_estimate"]), delta=0.00001,
            )

    def test_each_curve_is_monotonic_and_ordered_at_shared_kf_samples(self):
        groups = ("inf", "12", "6", "4", "3")
        curves = {}
        for group in groups:
            curve = sorted(
                (row for row in self.rows if row["b_over_h"] == group),
                key=lambda row: float(row["KFbeta"]),
            )
            curves[group] = curve
            kf = [float(row["KFbeta"]) for row in curve]
            kh = [float(row["KHbeta_estimate"]) for row in curve]
            self.assertTrue(all(a < b for a, b in zip(kf, kf[1:])))
            self.assertTrue(all(a < b for a, b in zip(kh, kh[1:])))
        for kf in (1.03, 1.04, 1.06, 1.08, 1.1, 1.2, 1.3, 1.5, 2.0, 3.0):
            values = [
                next(float(row["KHbeta_estimate"]) for row in curves[group]
                     if float(row["KFbeta"]) == kf)
                for group in groups
            ]
            self.assertTrue(all(a < b for a, b in zip(values, values[1:])))

    def test_axis_specific_pixel_uncertainty_model_reproduces_all_53_csv_bounds(self):
        components = self.meta["extraction"]["pixel_uncertainty_components"]
        self.assertAlmostEqual(components["x"]["combined_rss_px"], (1.5 ** 2 + 1.0 ** 2) ** 0.5)
        self.assertAlmostEqual(components["y"]["combined_rss_px"], (2.0 ** 2 + 1.0 ** 2) ** 0.5)

        def local_sensitivity(pixel, anchors):
            for (value0, pixel0), (value1, pixel1) in zip(anchors, anchors[1:]):
                if pixel0 <= pixel <= pixel1:
                    return abs((value1 - value0) / (pixel1 - pixel0))
            raise ValueError("pixel outside calibrated source axis")

        x_anchors = self.meta["axis_calibration"]["x"]["anchors_crop_px"]
        y_anchors = self.meta["axis_calibration"]["y"]["anchors_crop_px"]
        for row in self.rows:
            expected_x = round(
                local_sensitivity(float(row["pixel_x_600dpi_crop"]), x_anchors)
                * components["x"]["combined_rss_px"], 5
            )
            expected_y = round(
                local_sensitivity(float(row["pixel_y_600dpi_crop"]), y_anchors)
                * components["y"]["combined_rss_px"], 5
            )
            self.assertEqual(float(row["KFbeta_uncertainty"]), expected_x)
            self.assertEqual(float(row["KHbeta_uncertainty"]), expected_y)

    def test_crop_pixel_hash_and_overlay_reproduction_metadata_are_explicit(self):
        crop = self.meta["crop"]
        self.assertEqual(crop["pixel_array_sha256"],
                         "a86a25862667b7b32636713cb3aba90ce4b9b3f547618a86f4428e298c2d85c8")
        check = crop["reproduction_check"]
        self.assertEqual(check["source_page_crop_pixel_difference_max"], 0)
        self.assertEqual(check["changed_channel_count"], 0)
        self.assertIn("identical decoded RGB pixels", check["alternate_encoding_note"])
        self.assertEqual(
            self.meta["review"]["pixel_overlay_diagnostic"]["reproduction_status"],
            "superseded_not_reproduced_at_full_resolution",
        )

    def test_pixel_uncertainties_are_positive_and_bounded(self):
        for row in self.rows:
            self.assertGreater(float(row["KFbeta_uncertainty"]), 0)
            self.assertGreater(float(row["KHbeta_uncertainty"]), 0)
            self.assertLess(float(row["KFbeta_uncertainty"]), 0.03)
            self.assertLess(float(row["KHbeta_uncertainty"]), 0.05)

    def test_source_overlay_review_matches_all_five_curves(self):
        review = self.meta["review"]
        self.assertEqual(
            review["source_overlay_visual_review"],
            "superseded_previous_overlay_used_mismatched_coordinate_scale",
        )
        diagnostic = review["pixel_overlay_diagnostic"]
        self.assertEqual(diagnostic["points_with_nearest_residual_pixel"], 50)
        self.assertEqual(diagnostic["manually_seeded_axis_intersections"], 3)
        self.assertLess(diagnostic["nearest_residual_distance_px"]["mean"], 0.6)
        self.assertLess(diagnostic["nearest_residual_distance_px"]["max"], 4.0)
        self.assertIn("not a statistical confidence interval", diagnostic["caveat"])

    def test_metadata_records_local_hough_trace_not_global_line_fit(self):
        extraction = self.meta["extraction"]
        self.assertEqual(extraction["software"], "OpenCV 4.13.0")
        self.assertEqual(extraction["hough_lines_p"]["threshold"], 55)
        self.assertEqual(extraction["sample_count"], 53)
        self.assertIn("median centerline", extraction["method"])
        self.assertIn("not a single global straight-line fit", extraction["method"])


if __name__ == "__main__":
    unittest.main()
