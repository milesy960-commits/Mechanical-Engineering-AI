"""Source-raster Hough trace tests for Figure 10-20 panel b."""
import csv
import json
import unittest
from pathlib import Path

ROOT = next(parent for parent in Path(__file__).resolve().parents
            if (parent / "07-Mechanical-Knowledge").is_dir())
DATA = ROOT / "07-Mechanical-Knowledge" / "03-公式数据库"
TRACE = DATA / "齿轮图10-20_b_正火低碳钢铸钢_Hough中心线估读_v1.csv"
META = DATA / "齿轮图10-20_b_Hough中心线追踪方法与标定_v1.json"


def pixel_to_value(pixel, anchors):
    for (value0, pixel0), (value1, pixel1) in zip(anchors, anchors[1:]):
        if min(pixel0, pixel1) <= pixel <= max(pixel0, pixel1):
            return value0 + (pixel - pixel0) * (value1 - value0) / (pixel1 - pixel0)
    raise ValueError("pixel outside calibrated axis")


class Figure1020PanelBHoughTraceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.meta = json.loads(META.read_text(encoding="utf-8"))
        with TRACE.open(encoding="utf-8-sig", newline="") as stream:
            cls.rows = list(csv.DictReader(stream))

    def test_source_raster_crop_and_axis_provenance(self):
        self.assertEqual(self.meta["source_printed_page"], 219)
        self.assertEqual(self.meta["source_pdf_page"], 222)
        self.assertEqual(self.meta["page_raster"]["width_px"], 4225)
        self.assertEqual(self.meta["page_raster"]["height_px"], 6141)
        self.assertEqual(len(self.meta["page_raster"]["sha256"]), 64)
        self.assertEqual(self.meta["crop"]["rectangle_page_px"], [2500, 3500, 4050, 5150])
        self.assertEqual(self.meta["crop"]["width_px"], 1550)
        self.assertEqual(self.meta["crop"]["height_px"], 1650)
        self.assertEqual(len(self.meta["crop"]["sha256"]), 64)
        self.assertEqual(len(self.rows), 28)

    def test_four_curve_material_and_quality_grade_crosswalk(self):
        expected = {
            ("normalizing_low_carbon_steel_ME", "正火低碳钢", "ME"),
            ("cast_steel_ME", "铸钢", "ME"),
            ("normalizing_low_carbon_steel_ML_MQ", "正火低碳钢", "ML=MQ"),
            ("cast_steel_ML_MQ", "铸钢", "ML=MQ"),
        }
        self.assertEqual(
            {(r["curve_id"], r["material"], r["quality_grade"]) for r in self.rows},
            expected,
        )
        self.assertTrue(all("not_design_release" in r["verification_status"] for r in self.rows))

    def test_all_28_pixel_coordinates_reproduce_axis_values_and_uncertainty(self):
        x_anchors = self.meta["axes"]["x"]["anchors_crop_px"]
        y_anchors = self.meta["axes"]["y"]["anchors_crop_px"]
        components = self.meta["extraction"]["pixel_uncertainty_components"]
        def sensitivity(pixel, anchors):
            for (v0, p0), (v1, p1) in zip(anchors, anchors[1:]):
                if min(p0, p1) <= pixel <= max(p0, p1):
                    return abs((v1 - v0) / (p1 - p0))
            raise ValueError("pixel outside calibrated axis")
        for row in self.rows:
            x = float(row["pixel_x_600dpi_crop"])
            y = float(row["pixel_y_600dpi_crop"])
            self.assertAlmostEqual(pixel_to_value(x, x_anchors), float(row["hardness_HBW"]), delta=0.001)
            self.assertAlmostEqual(pixel_to_value(y, y_anchors), float(row["sigma_Flim_MPa"]), delta=0.001)
            expected_x = round(sensitivity(x, x_anchors) * components["x"]["combined_rss_px"], 3)
            expected_y = round(sensitivity(y, y_anchors) * components["y"]["combined_rss_px"], 3)
            self.assertEqual(float(row["hardness_uncertainty_HBW"]), expected_x)
            self.assertEqual(float(row["stress_uncertainty_MPa"]), expected_y)

    def test_curves_are_monotone_and_source_overlay_passes(self):
        for curve_id in {r["curve_id"] for r in self.rows}:
            curve = sorted((r for r in self.rows if r["curve_id"] == curve_id),
                           key=lambda r: int(r["sample_index"]))
            hardness = [float(r["hardness_HBW"]) for r in curve]
            stress = [float(r["sigma_Flim_MPa"]) for r in curve]
            self.assertTrue(all(a < b for a, b in zip(hardness, hardness[1:])))
            self.assertTrue(all(a < b for a, b in zip(stress, stress[1:])))
        review = self.meta["source_overlay_review"]
        self.assertEqual(review["status"], "passed_all_four_curve_groups_all_28_samples")
        self.assertEqual(review["samples_with_nearest_curve_pixel_within_2px"], 28)
        self.assertLess(review["nearest_residual_distance_px"]["mean"], 0.1)
        self.assertLessEqual(review["nearest_residual_distance_px"]["max"], 1.0)
        self.assertIn("not a statistical confidence interval", review["caveat"])

    def test_legacy_endpoint_estimates_are_separate_from_new_hough_trace(self):
        legacy = DATA / "齿轮图10-20_b_正火低碳钢铸钢_σFlim估读.csv"
        with legacy.open(encoding="utf-8-sig", newline="") as stream:
            old_rows = list(csv.DictReader(stream))
        self.assertEqual(len(old_rows), 28)
        self.assertTrue(all(r["method"] == "straight_segment_between_manual_endpoints" for r in old_rows))
        self.assertTrue(all(r["method"] == "local_hough_segment_centerline" for r in self.rows))
        self.assertNotEqual(
            [(r["pixel_x_figure_crop"], r["pixel_y_figure_crop"]) for r in old_rows],
            [(r["pixel_x_600dpi_crop"], r["pixel_y_600dpi_crop"]) for r in self.rows],
        )

    def test_line_style_legend_and_shared_grade_semantics_are_explicit(self):
        legend = self.meta["legend_crosswalk"]["printed_legend"]
        self.assertEqual(legend, {"thick_solid": "正火低碳钢", "thin_solid": "铸钢"})
        self.assertIn("shared source curve label", " ".join(self.meta["limits"]))


if __name__ == "__main__":
    unittest.main()
