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


def read_csv(path):
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


class TestPreliminaryGearChartDigitization(unittest.TestCase):
    def test_figure_10_13_has_expected_curve_grid_and_unverified_status(self):
        rows = read_csv(FIG_10_13)
        self.assertEqual(len(rows), 53)
        pairs = {(float(row["KHbeta"]), row["b_over_h"]) for row in rows}
        self.assertEqual(len(pairs), len(rows))
        self.assertEqual(
            {row["b_over_h"] for row in rows},
            {"3", "4", "6", "12", "inf"},
        )
        self.assertTrue(
            all(
                row["verification_status"]
                == "approximate_digitization_manual_review_required"
                for row in rows
            )
        )

    def test_figure_10_13_preliminary_curves_are_internally_monotonic(self):
        rows = read_csv(FIG_10_13)
        by_curve = {}
        for row in rows:
            by_curve.setdefault(row["b_over_h"], []).append(
                (float(row["KHbeta"]), float(row["KFbeta_estimate"]))
            )
        for curve, points in by_curve.items():
            points.sort()
            with self.subTest(curve=curve):
                for left, right in zip(points, points[1:]):
                    self.assertGreater(right[0], left[0])
                    self.assertGreater(right[1], left[1])

        by_x = {}
        for row in rows:
            by_x.setdefault(float(row["KHbeta"]), {})[row["b_over_h"]] = float(
                row["KFbeta_estimate"]
            )
        for khbeta, values in by_x.items():
            ordered = [values[key] for key in ("3", "4", "6", "12", "inf")]
            with self.subTest(KHbeta=khbeta):
                self.assertTrue(all(a > b for a, b in zip(ordered, ordered[1:])))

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


if __name__ == "__main__":
    unittest.main()
