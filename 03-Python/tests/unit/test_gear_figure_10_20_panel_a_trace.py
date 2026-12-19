"""Source-trace provenance checks for Figure 10-20 panel a."""
import csv
import json
import unittest
from pathlib import Path


ROOT = next(
    parent for parent in Path(__file__).resolve().parents
    if (parent / "07-Mechanical-Knowledge").is_dir()
)
DATA = ROOT / "07-Mechanical-Knowledge" / "03-公式数据库"
CSV_PATH = DATA / "齿轮图10-20_a_铸铁五条可见曲线Hough估读_v1.csv"
META_PATH = DATA / "齿轮图10-20_a_曲线追踪方法与标定_v1.json"


def pixel_to_value(pixel, anchors):
    for (value0, pixel0), (value1, pixel1) in zip(anchors, anchors[1:]):
        if min(pixel0, pixel1) <= pixel <= max(pixel0, pixel1):
            return value0 + (pixel - pixel0) * (value1 - value0) / (pixel1 - pixel0)
    raise ValueError("pixel outside calibrated axis")


class Figure1020PanelATraceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.meta = json.loads(META_PATH.read_text(encoding="utf-8"))
        with CSV_PATH.open(encoding="utf-8-sig", newline="") as stream:
            cls.rows = list(csv.DictReader(stream))

    def test_source_and_panel_provenance(self):
        self.assertEqual(self.meta["source_printed_page"], 219)
        self.assertEqual(self.meta["source_pdf_page"], 222)
        self.assertEqual(len(self.meta["source_pdf_sha256"]), 64)
        self.assertEqual(len(self.meta["page_raster"]["sha256"]), 64)
        self.assertEqual(len(self.meta["crop"]["sha256"]), 64)
        self.assertEqual(len(self.rows), 30)

    def test_five_visible_curves_keep_printed_quality_labels(self):
        self.assertEqual(
            {row["curve_id"] for row in self.rows},
            {f"a_curve_{i:02d}" for i in range(1, 6)},
        )
        self.assertEqual(
            {row["quality_grade_label"] for row in self.rows},
            {"ME", "ML=MQ"},
        )
        self.assertEqual(
            {row["material_family"] for row in self.rows},
            {"unassigned_pending_legend_line_style_crosswalk"},
        )
        self.assertTrue(all("not_design_release" in row["verification_status"] for row in self.rows))

    def test_axis_calibration_reproduces_all_values(self):
        x_anchors = self.meta["axes"]["x"]["anchors_panel_px"]
        y_anchors = self.meta["axes"]["y"]["anchors_panel_px"]
        for row in self.rows:
            self.assertAlmostEqual(
                pixel_to_value(float(row["pixel_x_panel_crop"]), x_anchors),
                float(row["hardness_HBW"]), delta=0.001,
            )
            self.assertAlmostEqual(
                pixel_to_value(float(row["pixel_y_panel_crop"]), y_anchors),
                float(row["sigma_Flim_MPa"]), delta=0.001,
            )

    def test_each_line_segment_is_monotone_and_has_positive_uncertainty(self):
        for curve_id in {row["curve_id"] for row in self.rows}:
            curve = sorted(
                (row for row in self.rows if row["curve_id"] == curve_id),
                key=lambda row: int(row["sample_index"]),
            )
            hardness = [float(row["hardness_HBW"]) for row in curve]
            stress = [float(row["sigma_Flim_MPa"]) for row in curve]
            self.assertTrue(all(a < b for a, b in zip(hardness, hardness[1:])))
            self.assertTrue(all(a < b for a, b in zip(stress, stress[1:])))
            for row in curve:
                self.assertGreater(float(row["hardness_uncertainty_HBW"]), 0)
                self.assertGreater(float(row["stress_uncertainty_MPa"]), 0)


if __name__ == "__main__":
    unittest.main()
