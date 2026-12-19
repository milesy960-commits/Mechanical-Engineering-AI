"""Integrity checks for preliminary gear chart digitization.

These tests validate dataset structure and internal curve consistency only.
They do NOT certify the approximate image reads as source-accurate engineering data.
"""
import csv
import math
import unittest
from pathlib import Path


REPO_ROOT = next(
    parent
    for parent in Path(__file__).resolve().parents
    if (parent / "07-Mechanical-Knowledge").is_dir()
)
FIG_10_13 = (
    REPO_ROOT
    / "07-Mechanical-Knowledge"
    / "03-公式数据库"
    / "齿轮图10-13_KFbeta初步数字化.csv"
)
FIG_10_8 = (
    REPO_ROOT
    / "07-Mechanical-Knowledge"
    / "03-公式数据库"
    / "齿轮图10-8_KV初步数字化.csv"
)
FIG_10_8_SECOND_PASS = (
    REPO_ROOT
    / "07-Mechanical-Knowledge"
    / "03-公式数据库"
    / "齿轮图10-8_KV第二轮目视复核.csv"
)
FIG_10_13_SECOND_PASS = (
    REPO_ROOT
    / "07-Mechanical-Knowledge"
    / "03-公式数据库"
    / "齿轮图10-13_KFbeta第二轮叠加目视复核.csv"
)
GEAR_LIFE_GROUPS = (
    REPO_ROOT
    / "07-Mechanical-Knowledge"
    / "03-公式数据库"
    / "齿轮疲劳寿命系数图10-18_10-19材料组映射.csv"
)


def read_csv(path):
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


class TestPreliminaryGearChartDigitization(unittest.TestCase):
    def test_figure_10_13_has_expected_curve_grid_and_unverified_status(self):
        rows = read_csv(FIG_10_13)
        self.assertEqual(len(rows), 53)
        pairs = {(float(row["KFbeta_sample"]), row["b_over_h"]) for row in rows}
        self.assertEqual(len(pairs), len(rows))
        kf_values = [float(row["KFbeta_sample"]) for row in rows]
        kh_values = [float(row["KHbeta_estimate"]) for row in rows]
        self.assertGreaterEqual(min(kf_values), 1.03)
        self.assertLessEqual(max(kf_values), 4.0)
        self.assertGreaterEqual(min(kh_values), 1.03)
        self.assertLessEqual(max(kh_values), 6.0)
        self.assertEqual(
            {row["b_over_h"] for row in rows},
            {"3", "4", "6", "12", "inf"},
        )
        self.assertTrue(
            all(
                row["verification_status"]
                == "corrected_axis_semantics_manual_chart_estimate_not_design_release"
                for row in rows
            )
        )

    def test_figure_10_13_preliminary_curves_are_internally_monotonic(self):
        rows = read_csv(FIG_10_13)
        by_curve = {}
        for row in rows:
            by_curve.setdefault(row["b_over_h"], []).append(
                (float(row["KFbeta_sample"]), float(row["KHbeta_estimate"]))
            )
        for curve, points in by_curve.items():
            points.sort()
            with self.subTest(curve=curve):
                for left, right in zip(points, points[1:]):
                    self.assertGreater(right[0], left[0])
                    self.assertGreater(right[1], left[1])


    def test_figure_10_8_samples_remain_explicitly_unverified(self):
        rows = read_csv(FIG_10_8)
        self.assertGreaterEqual(len(rows), 40)
        self.assertEqual(
            {row["verification_status"] for row in rows},
            {"初步图像读数"},
        )
        self.assertEqual(
            {int(row["curve_C"]) for row in rows},
            {6, 7, 8, 9, 10, 11, 12},
        )
        for row in rows:
            self.assertTrue(math.isfinite(float(row["dynamic_factor_KV"])))
            self.assertGreaterEqual(float(row["dynamic_factor_KV"]), 1.0)


    def test_figure_10_8_second_pass_preserves_values_and_provenance(self):
        first_pass = read_csv(FIG_10_8)
        second_pass = read_csv(FIG_10_8_SECOND_PASS)
        self.assertEqual(len(first_pass), len(second_pass))
        self.assertTrue(
            all(
                row["verification_status"] == "第二轮高分辨率目视复核（估读）"
                for row in second_pass
            )
        )
        for first, second in zip(first_pass, second_pass):
            with self.subTest(curve=first["curve_C"], speed=first["pitch_line_velocity_m_s"]):
                self.assertEqual(first["curve_C"], second["curve_C"])
                self.assertEqual(
                    first["pitch_line_velocity_m_s"],
                    second["pitch_line_velocity_m_s"],
                )
                self.assertEqual(
                    first["dynamic_factor_KV"],
                    second["dynamic_factor_KV"],
                )



    def test_figure_10_13_second_pass_overlay_preserves_estimates(self):
        first_pass = read_csv(FIG_10_13)
        second_pass = read_csv(FIG_10_13_SECOND_PASS)
        self.assertEqual(len(first_pass), 53)
        self.assertEqual(len(first_pass), len(second_pass))
        self.assertTrue(
            all(
                row["verification_status"]
                == "corrected_axis_semantics_manual_chart_estimate_not_design_release"
                for row in second_pass
            )
        )
        for first, second in zip(first_pass, second_pass):
            with self.subTest(curve=first["b_over_h"], KFbeta=first["KFbeta_sample"]):
                self.assertEqual(first["KFbeta_sample"], second["KFbeta_sample"])
                self.assertEqual(first["b_over_h"], second["b_over_h"])
                self.assertEqual(
                    first["KHbeta_estimate"],
                    second["KHbeta_estimate"],
                )



    def test_figure_10_18_and_10_19_material_group_mapping_is_source_traced(self):
        rows = read_csv(GEAR_LIFE_GROUPS)
        self.assertEqual(len(rows), 8)
        self.assertEqual(
            {(row["figure_id"], row["curve_group"]) for row in rows},
            {
                ("图10-18", "1"), ("图10-18", "2"),
                ("图10-18", "3"), ("图10-18", "4"),
                ("图10-19", "1"), ("图10-19", "2"),
                ("图10-19", "3"), ("图10-19", "4"),
            },
        )
        self.assertTrue(
            all(row["verification_status"] == "原书扫描页已核读" for row in rows)
        )
        self.assertTrue(
            all(
                (row["printed_page"], row["pdf_page"])
                == (("218", "221") if row["figure_id"] == "图10-18" else ("219", "222"))
                for row in rows
            )
        )



if __name__ == "__main__":
    unittest.main()
