"""Regression checks for the left-side partial branches of Fig.10-20(c)."""
import csv
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "07-Mechanical-Knowledge" / "03-公式数据库"
CSV_PATH = DATA / "齿轮图10-20_c_左侧局部曲线分支源图追踪_v1.csv"

X_ANCHORS = [(100.0, 32.0), (200.0, 299.0), (300.0, 558.0), (400.0, 829.0)]
Y_ANCHORS = [(800.0, 26.0), (600.0, 177.0), (400.0, 330.0), (200.0, 484.0)]


def read_rows():
    with CSV_PATH.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def pixel_to_axis(pixel, anchors):
    for (value0, px0), (value1, px1) in zip(anchors, anchors[1:]):
        if min(px0, px1) <= pixel <= max(px0, px1):
            return value0 + (pixel - px0) * (value1 - value0) / (px1 - px0)
    raise ValueError("pixel outside calibration")


class Figure1020CLeftBranchTraceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = read_rows()

    def test_branch_counts_and_total_samples(self):
        self.assertEqual(len(self.rows), 27)
        self.assertEqual(
            Counter(row["curve_id"] for row in self.rows),
            {
                "left_ME_upper": 6,
                "left_MQ_lower_dashed": 6,
                "left_ME_lower_solid": 4,
                "left_ML_EQ_MQ_dashed": 5,
                "left_ML_solid": 6,
            },
        )

    def test_source_provenance_and_nonrelease_state(self):
        self.assertEqual({row["source_printed_page"] for row in self.rows}, {"220"})
        self.assertEqual({row["source_pdf_page"] for row in self.rows}, {"223"})
        self.assertEqual({row["source_pdf_sha256"] for row in self.rows}, {
            "961199b5931f3f4c09fe6387b295ab814ad7a5a26489eafdc4e54343f686dd00"
        })
        self.assertEqual({row["source_crop_sha256"] for row in self.rows}, {
            "48fe0700d96216e20df0d2c2c0197f089448b3dcc0e9ac1f3eef075a1fef4808"
        })
        self.assertEqual(
            {row["verification_status"] for row in self.rows},
            {"source_image_left_branch_centerline_estimate_material_crosswalk_pending_not_design_release"},
        )

    def test_pixel_coordinates_reproduce_axis_values(self):
        for row in self.rows:
            self.assertAlmostEqual(
                float(row["hardness_HBW"]),
                pixel_to_axis(float(row["pixel_x_crop"]), X_ANCHORS),
                delta=0.001,
            )
            self.assertAlmostEqual(
                float(row["sigma_Flim_MPa"]),
                pixel_to_axis(float(row["pixel_y_crop"]), Y_ANCHORS),
                delta=0.01,
            )

    def test_uncertainty_is_positive_and_material_mapping_is_blocked(self):
        for row in self.rows:
            self.assertGreater(float(row["hardness_uncertainty_HBW"]), 0.0)
            self.assertGreater(float(row["stress_uncertainty_MPa"]), 0.0)
            self.assertEqual(row["material_family_mapping_status"], "unknown_pending_legend_crosswalk")

    def test_no_left_branch_is_extended_beyond_visible_hardness_range(self):
        for row in self.rows:
            self.assertGreaterEqual(float(row["hardness_HBW"]), 100.0)
            self.assertLess(float(row["hardness_HBW"]), 200.0)


if __name__ == "__main__":
    unittest.main()
