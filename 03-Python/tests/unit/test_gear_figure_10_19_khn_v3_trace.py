"""Regression checks for the v3 source-image trace of Fig.10-19 KHN."""
import csv
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "07-Mechanical-Knowledge" / "03-公式数据库"
CSV_PATH = DATA / "齿轮图10-19_KHN原图中心线追踪_v3_估读.csv"


def read_rows():
    with CSV_PATH.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


class Figure1019KHNV3TraceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = read_rows()

    def test_row_count_and_four_group_sample_counts(self):
        self.assertEqual(len(self.rows), 156)
        counts = Counter(row["curve_group"] for row in self.rows)
        self.assertEqual(counts, {"1": 26, "2": 66, "3": 32, "4": 32})

    def test_source_pages_hashes_and_release_status_are_consistent(self):
        self.assertEqual({row["source_printed_page"] for row in self.rows}, {"219"})
        self.assertEqual({row["source_pdf_page"] for row in self.rows}, {"222"})
        self.assertEqual({row["source_page_raster"] for row in self.rows}, {"p222_250.png"})
        self.assertEqual({row["source_crop_file"] for row in self.rows}, {"fig10_19_crop.png"})
        self.assertEqual(
            {row["source_crop_rect_on_page_px"] for row in self.rows},
            {"250,250,1320,1400"},
        )
        self.assertEqual(
            {row["verification_status"] for row in self.rows},
            {"source_image_trace_estimate_not_design_release"},
        )
        for field in ("source_page_sha256", "source_crop_sha256"):
            self.assertEqual({len(row[field]) for row in self.rows}, {64})

    def test_cycles_increase_and_life_factor_never_increases(self):
        for group in ("1", "2", "3", "4"):
            curve = sorted(
                (row for row in self.rows if row["curve_group"] == group),
                key=lambda row: int(row["point_index"]),
            )
            cycles = [float(row["N_cycles_estimate"]) for row in curve]
            factors = [float(row["K_HN_estimate"]) for row in curve]
            self.assertTrue(all(a < b for a, b in zip(cycles, cycles[1:])))
            self.assertTrue(all(a >= b for a, b in zip(factors, factors[1:])))

    def test_each_point_has_positive_uncertainty_and_finite_coordinates(self):
        for row in self.rows:
            self.assertGreater(float(row["log10_N_uncertainty_estimate"]), 0.0)
            self.assertGreater(float(row["K_HN_uncertainty_estimate"]), 0.0)
            self.assertGreater(float(row["pixel_halfwidth_curve"]), 0.0)
            self.assertGreater(float(row["pixel_halfwidth_axis_calibration"]), 0.0)
            for field in (
                "N_cycles_estimate", "K_HN_estimate",
                "pixel_x_crop", "pixel_y_crop",
            ):
                value = float(row[field])
                self.assertTrue(value == value and abs(value) != float("inf"))

    def test_trace_stays_on_pre_Nc_branches_not_crosshatched_region(self):
        upper_bounds = {"1": 1.1e9, "2": 5.0e7, "3": 2.0e6, "4": 2.0e6}
        for group, limit in upper_bounds.items():
            cycles = [
                float(row["N_cycles_estimate"])
                for row in self.rows if row["curve_group"] == group
            ]
            self.assertLess(max(cycles), limit)
            self.assertGreater(min(cycles), 0.0)


if __name__ == "__main__":
    unittest.main()
