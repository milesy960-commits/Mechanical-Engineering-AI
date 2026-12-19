"""Guard the corrected axis semantics of the Chapter 10 Figure 10-13 source CSV."""
import csv
import unittest
from pathlib import Path


class Figure1013DigitizationDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = (
            Path(__file__).resolve().parents[3]
            / "07-Mechanical-Knowledge"
            / "03-公式数据库"
            / "齿轮图10-13_KFbeta第二轮叠加目视复核.csv"
        )
        with path.open(encoding="utf-8-sig", newline="") as stream:
            cls.rows = list(csv.DictReader(stream))

    def test_correct_axis_semantics_and_five_curves(self):
        self.assertEqual(len(self.rows), 53)
        self.assertEqual(
            list(self.rows[0]),
            [
                "KFbeta_sample",
                "b_over_h",
                "KHbeta_estimate",
                "pixel_x_chart_crop_2x",
                "pixel_y_chart_crop_2x",
                "source_printed_page",
                "source_pdf_page",
                "verification_status",
            ],
        )
        self.assertEqual(
            {row["b_over_h"] for row in self.rows},
            {"3", "4", "6", "12", "inf"},
        )
        self.assertTrue(
            all("not_design_release" in row["verification_status"] for row in self.rows)
        )

    def test_each_curve_is_monotonic_in_chart_coordinates(self):
        for ratio in ("3", "4", "6", "12", "inf"):
            rows = [row for row in self.rows if row["b_over_h"] == ratio]
            rows.sort(key=lambda row: float(row["KFbeta_sample"]))
            x = [float(row["KFbeta_sample"]) for row in rows]
            y = [float(row["KHbeta_estimate"]) for row in rows]
            self.assertTrue(all(a < b for a, b in zip(x, x[1:])), ratio)
            self.assertTrue(all(a < b for a, b in zip(y, y[1:])), ratio)
            self.assertEqual(
                {row["source_printed_page"] for row in rows}, {"210"}
            )
            self.assertEqual(
                {row["source_pdf_page"] for row in rows}, {"213"}
            )


if __name__ == "__main__":
    unittest.main()
