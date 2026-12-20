"""Regression checks for the v3 source-image trace of Fig.10-18 KFN."""
import csv
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "07-Mechanical-Knowledge" / "03-公式数据库"
CSV_PATH = DATA / "齿轮图10-18_KFN原图中心线追踪_v3_估读.csv"


def read_rows():
    with CSV_PATH.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


class Figure1018KFNv3TraceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = read_rows()

    def test_row_count_and_group_counts(self):
        self.assertEqual(len(self.rows), 269)
        self.assertEqual(
            Counter(row["curve_group"] for row in self.rows),
            {"1": 52, "2": 73, "3": 73, "4": 71},
        )

    def test_source_provenance_and_estimate_status(self):
        self.assertEqual({row["source_printed_page"] for row in self.rows}, {"218"})
        self.assertEqual({row["source_pdf_page"] for row in self.rows}, {"221"})
        self.assertEqual({row["source_page_raster"] for row in self.rows}, {"p221_250.png"})
        self.assertEqual({row["source_crop_file"] for row in self.rows}, {"fig10_18_crop.png"})
        self.assertEqual(
            {row["source_crop_rect_on_page_px"] for row in self.rows},
            {"330,1350,1460,2150"},
        )
        self.assertEqual(
            {row["verification_status"] for row in self.rows},
            {"source_image_trace_estimate_not_design_release"},
        )
        for field in ("source_page_sha256", "source_crop_sha256"):
            self.assertEqual({len(row[field]) for row in self.rows}, {64})

    def test_cycles_increase_and_kfn_is_nonincreasing_with_pixel_tolerance(self):
        for group in ("1", "2", "3", "4"):
            curve = sorted(
                (row for row in self.rows if row["curve_group"] == group),
                key=lambda row: int(row["point_index"]),
            )
            cycles = [float(row["N_cycles_estimate"]) for row in curve]
            factors = [float(row["K_FN_estimate"]) for row in curve]
            self.assertTrue(all(a < b for a, b in zip(cycles, cycles[1:])))
            max_upward = max(
                [0.0] + [b - a for a, b in zip(factors, factors[1:])]
            )
            self.assertLessEqual(max_upward, 0.005)

    def test_uncertainties_are_positive_and_values_are_finite(self):
        for row in self.rows:
            self.assertGreater(float(row["log10_N_uncertainty_estimate"]), 0.0)
            self.assertGreater(float(row["K_FN_uncertainty_estimate"]), 0.0)
            self.assertGreater(float(row["pixel_halfwidth_curve"]), 0.0)
            self.assertGreater(float(row["pixel_halfwidth_axis_calibration"]), 0.0)
            for field in ("N_cycles_estimate", "K_FN_estimate", "pixel_x_crop", "pixel_y_crop"):
                value = float(row[field])
                self.assertTrue(value == value and abs(value) != float("inf"))

    def test_only_pre_Nc_curve_branches_are_present(self):
        for group in ("1", "2", "3", "4"):
            cycles = [
                float(row["N_cycles_estimate"])
                for row in self.rows if row["curve_group"] == group
            ]
            self.assertGreater(min(cycles), 0.0)
            self.assertLess(max(cycles), 3.2e6)


if __name__ == "__main__":
    unittest.main()
