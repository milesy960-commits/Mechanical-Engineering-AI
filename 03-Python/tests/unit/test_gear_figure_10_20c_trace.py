"""Checks for partial source-raster trace of Figure 10-20(c)."""
import csv
import json
import math
import unittest
from pathlib import Path

ROOT = next(parent for parent in Path(__file__).resolve().parents
            if (parent / "07-Mechanical-Knowledge").is_dir())
DATA = ROOT / "07-Mechanical-Knowledge" / "03-公式数据库"
CSV_PATH = DATA / "齿轮图10-20_c_调质钢五条右侧曲线Hough估读_v1.csv"
META_PATH = DATA / "齿轮图10-20_c_曲线追踪方法与标定_v1.json"


def axis_value(pixel, anchors):
    for (v0, p0), (v1, p1) in zip(anchors, anchors[1:]):
        if p0 <= pixel <= p1:
            return v0 + (pixel - p0) * (v1 - v0) / (p1 - p0)
    raise ValueError("pixel outside calibrated axis")


class Figure1020PanelCTraceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.meta = json.loads(META_PATH.read_text(encoding="utf-8"))
        with CSV_PATH.open(encoding="utf-8-sig", newline="") as stream:
            cls.rows = list(csv.DictReader(stream))

    def test_source_hashes_and_page_coordinates_are_recorded(self):
        self.assertEqual(self.meta["source_printed_page"], 220)
        self.assertEqual(self.meta["source_pdf_page"], 223)
        self.assertEqual(self.meta["page_raster"]["width_px"], 2109)
        self.assertEqual(self.meta["page_raster"]["height_px"], 3033)
        for key in ("source_pdf_sha256",):
            self.assertEqual(len(self.meta[key]), 64)
        self.assertEqual(len(self.meta["page_raster"]["sha256"]), 64)
        self.assertEqual(len(self.meta["crop"]["sha256"]), 64)
        self.assertEqual(self.meta["crop"]["width_px"], 940)
        self.assertEqual(self.meta["crop"]["height_px"], 600)

    def test_five_labelled_branches_and_thirty_points_are_present(self):
        self.assertEqual(len(self.rows), 30)
        self.assertEqual(
            {row["curve_id"] for row in self.rows},
            {"ME_upper", "MQ", "ME_mid", "ML_EQ_MQ", "ML"},
        )
        self.assertEqual(
            {row["quality_grade_label"] for row in self.rows},
            {"ME_upper", "MQ", "ME_mid", "ML=MQ", "ML"},
        )
        self.assertEqual(
            {row["material_family_mapping_status"] for row in self.rows},
            {"unknown_pending_legend_crosswalk"},
        )
        self.assertEqual(
            {row["verification_status"] for row in self.rows},
            {"local_Hough_centerline_estimate_material_crosswalk_pending_not_design_release"},
        )

    def test_stored_pixels_reproduce_hbw_and_stress_axes(self):
        xa = self.meta["axis_calibration"]["x"]["anchors_crop_px"]
        ya = self.meta["axis_calibration"]["y"]["anchors_crop_px"]
        for row in self.rows:
            self.assertAlmostEqual(
                axis_value(float(row["pixel_x_crop"]), xa),
                float(row["hardness_HBW"]), delta=0.001,
            )
            self.assertAlmostEqual(
                axis_value(float(row["pixel_y_crop"]), ya),
                float(row["sigma_Flim_MPa"]), delta=0.02,
            )

    def test_each_branch_is_monotonic_and_uncertainty_is_positive(self):
        for curve_id in ("ME_upper", "MQ", "ME_mid", "ML_EQ_MQ", "ML"):
            curve = sorted(
                (row for row in self.rows if row["curve_id"] == curve_id),
                key=lambda row: int(row["sample_index"]),
            )
            self.assertEqual(len(curve), 6)
            hardness = [float(row["hardness_HBW"]) for row in curve]
            stress = [float(row["sigma_Flim_MPa"]) for row in curve]
            self.assertTrue(all(a < b for a, b in zip(hardness, hardness[1:])))
            self.assertTrue(all(a < b for a, b in zip(stress, stress[1:])))
            for row in curve:
                self.assertGreater(float(row["hardness_uncertainty_HBW"]), 0)
                self.assertGreater(float(row["stress_uncertainty_MPa"]), 0)
                self.assertTrue(math.isfinite(float(row["hardness_uncertainty_HBW"])))
                self.assertTrue(math.isfinite(float(row["stress_uncertainty_MPa"])))

    def test_material_mapping_and_design_release_remain_blocked(self):
        self.assertIn("Pending independent legend line-style crosswalk",
                      self.meta["extraction"]["material_mapping"])
        self.assertTrue(all("not_design_release" in row["verification_status"]
                            for row in self.rows))
        self.assertIn("partial branches only", " ".join(self.meta["limits"]))


if __name__ == "__main__":
    unittest.main()
