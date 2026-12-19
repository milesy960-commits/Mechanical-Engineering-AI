"""Source-raster Hough trace regression tests for Figure 10-21 panel b."""
import csv
import json
import unittest
from pathlib import Path


ROOT = next(
    parent for parent in Path(__file__).resolve().parents
    if (parent / "07-Mechanical-Knowledge").is_dir()
)
DATA = ROOT / "07-Mechanical-Knowledge" / "03-公式数据库"
TRACE = DATA / "齿轮图10-21_b_正火处理钢铸钢_Hough源图复核_v2.csv"
META = DATA / "齿轮图10-21_b_Hough追踪方法与标定_v2.json"
LEGACY = DATA / "齿轮图10-21_b_正火处理钢铸钢_σHlim估读.csv"


def pixel_to_value(pixel, anchors):
    for (value0, pixel0), (value1, pixel1) in zip(anchors, anchors[1:]):
        if min(pixel0, pixel1) <= pixel <= max(pixel0, pixel1):
            return value0 + (pixel - pixel0) * (value1 - value0) / (pixel1 - pixel0)
    raise ValueError("pixel outside calibrated axis")


class Figure1021PanelBHoughTraceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.meta = json.loads(META.read_text(encoding="utf-8"))
        with TRACE.open(encoding="utf-8-sig", newline="") as stream:
            cls.rows = list(csv.DictReader(stream))
        with LEGACY.open(encoding="utf-8-sig", newline="") as stream:
            cls.legacy = list(csv.DictReader(stream))

    def test_source_page_crop_and_sample_provenance(self):
        self.assertEqual(self.meta["source_printed_page"], 221)
        self.assertEqual(self.meta["source_pdf_page"], 224)
        self.assertEqual(len(self.meta["source_pdf_sha256"]), 64)
        self.assertEqual(len(self.meta["page_raster"]["sha256"]), 64)
        self.assertEqual(len(self.meta["crop"]["sha256"]), 64)
        self.assertEqual(len(self.rows), 28)

    def test_four_material_grade_curves_are_kept_separate(self):
        expected = {
            ("normalizing_steel_ME", "正火低碳钢", "ME"),
            ("cast_steel_ME", "铸钢", "ME"),
            ("normalizing_steel_ML_MQ", "正火低碳钢", "ML=MQ"),
            ("cast_steel_ML_MQ", "铸钢", "ML=MQ"),
        }
        actual = {
            (row["curve_id"], row["material"], row["quality_grade"])
            for row in self.rows
        }
        self.assertEqual(actual, expected)
        self.assertTrue(all("not_design_release" in row["verification_status"] for row in self.rows))

    def test_axis_calibration_reproduces_hough_coordinates(self):
        x_anchors = self.meta["axes"]["x"]["anchors_panel_px"]
        y_anchors = self.meta["axes"]["y"]["anchors_panel_px"]
        for row in self.rows:
            self.assertAlmostEqual(
                pixel_to_value(float(row["pixel_x_panel_crop"]), x_anchors),
                float(row["hardness_HBW"]), delta=0.003,
            )
            self.assertAlmostEqual(
                pixel_to_value(float(row["pixel_y_panel_crop"]), y_anchors),
                float(row["sigma_Hlim_MPa"]), delta=0.003,
            )

    def test_each_curve_is_monotone_and_uncertainty_is_positive(self):
        for curve_id in {row["curve_id"] for row in self.rows}:
            curve = sorted(
                (row for row in self.rows if row["curve_id"] == curve_id),
                key=lambda row: int(row["sample_index"]),
            )
            hardness = [float(row["hardness_HBW"]) for row in curve]
            stress = [float(row["sigma_Hlim_MPa"]) for row in curve]
            self.assertTrue(all(a < b for a, b in zip(hardness, hardness[1:])))
            self.assertTrue(all(a < b for a, b in zip(stress, stress[1:])))
            for row in curve:
                self.assertGreater(float(row["hardness_uncertainty_HBW"]), 0)
                self.assertGreater(float(row["stress_uncertainty_MPa"]), 0)

    def test_source_overlay_audit_covers_all_four_curves(self):
        review = self.meta["review"]
        self.assertEqual(
            review["source_overlay_visual_review"],
            "passed_all_four_curve_groups_all_28_samples",
        )
        diagnostic = review["pixel_overlay_diagnostic"]
        self.assertEqual(diagnostic["sample_count"], 28)
        self.assertEqual(diagnostic["samples_with_curve_pixel_within_4px"], 28)
        self.assertLess(diagnostic["nearest_residual_distance_px"]["mean"], 0.75)
        self.assertLessEqual(diagnostic["nearest_residual_distance_px"]["max"], 3.0)
        self.assertEqual(
            set(diagnostic["nearest_residual_distance_px"]["by_curve"]),
            {"normalizing_steel_ME", "cast_steel_ME",
             "normalizing_steel_ML_MQ", "cast_steel_ML_MQ"},
        )
        self.assertIn("not a statistical confidence interval", diagnostic["caveat"])

    def test_hough_endpoints_agree_with_legacy_manual_estimates_within_review_tolerance(self):
        for curve_id in {row["curve_id"] for row in self.rows}:
            for sample_index in ("0", "6"):
                traced = next(
                    row for row in self.rows
                    if row["curve_id"] == curve_id and row["sample_index"] == sample_index
                )
                legacy = next(
                    row for row in self.legacy
                    if row["curve_id"] == curve_id and row["sample_index"] == sample_index
                )
                self.assertLess(
                    abs(float(traced["hardness_HBW"]) - float(legacy["hardness_HBW"])),
                    5.0,
                )
                self.assertLess(
                    abs(float(traced["sigma_Hlim_MPa"]) - float(legacy["sigma_Hlim_MPa"])),
                    8.0,
                )


if __name__ == "__main__":
    unittest.main()
