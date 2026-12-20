"""Regression checks for the v2 centerline trace of Figure 10-21(a)."""
import csv
import math
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "07-Mechanical-Knowledge" / "03-公式数据库"
TRACE_PATH = DATA / "齿轮图10-21_a_铸铁六分支中心线追踪_v2_估读.csv"
LEGACY_PATH = DATA / "齿轮图10-21_a_铸铁六分支源图候选点_v1.csv"

X_ANCHORS = [(285.0, 100.0), (405.0, 150.0), (529.0, 200.0),
             (648.0, 250.0), (767.0, 300.0), (888.0, 350.0)]
Y_ANCHORS = [(397.0, 700.0), (536.0, 600.0), (675.0, 500.0),
             (813.0, 400.0), (951.0, 300.0)]


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def pixel_to_axis(pixel, anchors):
    for (p0, v0), (p1, v1) in zip(anchors, anchors[1:]):
        if p0 <= pixel <= p1:
            return v0 + (pixel - p0) * (v1 - v0) / (p1 - p0)
    raise ValueError("pixel outside calibration")


class Figure1021ACastIronTraceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = read_csv(TRACE_PATH)

    def test_six_branches_and_228_centerline_points(self):
        self.assertEqual(len(self.rows), 228)
        self.assertEqual(
            Counter(row["curve_id"] for row in self.rows),
            {
                "ductile_ME": 39,
                "ductile_shared": 46,
                "malleable_ME": 31,
                "malleable_shared": 47,
                "gray_ME": 35,
                "gray_shared": 30,
            },
        )

    def test_material_and_quality_mapping_matches_original_legend(self):
        expected = {
            "ductile_ME": ("球墨铸铁", "ME"),
            "ductile_shared": ("球墨铸铁", "ML=MQ"),
            "malleable_ME": ("可锻铸铁", "ME"),
            "malleable_shared": ("可锻铸铁", "ML=MQ"),
            "gray_ME": ("灰铸铁", "ME"),
            "gray_shared": ("灰铸铁", "ML=MQ"),
        }
        for curve_id, pair in expected.items():
            rows = [r for r in self.rows if r["curve_id"] == curve_id]
            self.assertEqual({(r["material_family"], r["quality_grade_label"]) for r in rows}, {pair})

    def test_source_page_crop_hash_and_release_status(self):
        self.assertEqual({r["source_printed_page"] for r in self.rows}, {"221"})
        self.assertEqual({r["source_pdf_page"] for r in self.rows}, {"224"})
        self.assertEqual({r["source_page_sha256"] for r in self.rows}, {
            "68bb27fb3906b5e6e7b63c00e477287d6748fd466b1ebfea071a08f7185cbce4"
        })
        self.assertEqual({r["source_crop_sha256"] for r in self.rows}, {
            "487ae03d7a4b558f688ce8e58f35fc95335f6724f6fa14a2b1977f49546f7db0"
        })
        self.assertEqual(
            {r["verification_status"] for r in self.rows},
            {"source_image_centerline_trace_estimate_not_design_release"},
        )

    def test_pixel_coordinates_reproduce_axis_values(self):
        for row in self.rows:
            self.assertAlmostEqual(
                float(row["hardness_HBW_estimate"]),
                pixel_to_axis(float(row["pixel_x_page"]), X_ANCHORS),
                delta=0.001,
            )
            self.assertAlmostEqual(
                float(row["sigma_Hlim_MPa_estimate"]),
                pixel_to_axis(float(row["pixel_y_page"]), Y_ANCHORS),
                delta=0.01,
            )

    def test_curves_are_monotone_and_stay_within_calibrated_range(self):
        for curve_id in {r["curve_id"] for r in self.rows}:
            curve = sorted(
                (r for r in self.rows if r["curve_id"] == curve_id),
                key=lambda r: int(r["point_index"]),
            )
            hb = [float(r["hardness_HBW_estimate"]) for r in curve]
            sig = [float(r["sigma_Hlim_MPa_estimate"]) for r in curve]
            self.assertTrue(all(a < b for a, b in zip(hb, hb[1:])))
            self.assertTrue(all(a <= b for a, b in zip(sig, sig[1:])))
            self.assertTrue(all(300.0 <= value <= 700.0 for value in sig))

    def test_uncertainties_are_positive(self):
        for row in self.rows:
            self.assertGreater(float(row["hardness_uncertainty_HBW"]), 0.0)
            self.assertGreater(float(row["stress_uncertainty_MPa"]), 0.0)

    def test_legacy_28_candidates_agree_with_v2_centerlines(self):
        legacy = read_csv(LEGACY_PATH)
        self.assertEqual(len(legacy), 28)
        for old in legacy:
            curve = [r for r in self.rows if r["curve_id"] == old["curve_id"]]
            old_x = float(old["pixel_x_page"])
            old_y = float(old["pixel_y_page"])
            nearest = min(
                math.hypot(float(r["pixel_x_page"]) - old_x,
                           float(r["pixel_y_page"]) - old_y)
                for r in curve
            )
            self.assertLessEqual(nearest, 4.0)


if __name__ == "__main__":
    unittest.main()
