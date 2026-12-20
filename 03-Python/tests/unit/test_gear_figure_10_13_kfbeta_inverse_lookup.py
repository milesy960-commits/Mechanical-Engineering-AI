import csv
import unittest
from pathlib import Path

from mechcalc.machine_elements.gear_figure_10_13_kfbeta import (
    estimate_spur_gear_face_load_factor_from_figure_10_13,
)
from mechcalc.machine_elements.gear_figure_10_13_kfbeta_data import (\n    FIGURE_10_13_KFBETA_SAMPLES, FIGURE_10_13_SCAN_DISTORTION_BOUNDS\n)


ROOT = next(parent for parent in Path(__file__).resolve().parents if (parent / "07-Mechanical-Knowledge").is_dir())
SOURCE_CSV = ROOT / "07-Mechanical-Knowledge" / "03-公式数据库" / "齿轮图10-13_KFbeta_KHbeta原尺寸中心线复核_v4_含扫描畸变保守误差.csv"


class Figure1013KFbetaInverseLookupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with SOURCE_CSV.open(encoding="utf-8-sig", newline="") as stream:
            cls.rows = list(csv.DictReader(stream))

    def test_embedded_samples_match_all_67_source_csv_rows(self):
        self.assertEqual(len(self.rows), 67)
        expected_counts = {"inf": 14, "12": 14, "6": 14, "4": 13, "3": 12}
        self.assertEqual({key: len(value) for key, value in FIGURE_10_13_KFBETA_SAMPLES.items()}, expected_counts)
        embedded = {
            (key, point[0], point[1], point[2], point[3])
            for key, points in FIGURE_10_13_KFBETA_SAMPLES.items()
            for point in points
        }
        source = {
            ("inf" if row["b_over_h"] == "inf" else row["b_over_h"],
             float(row["KFbeta"]), float(row["KHbeta_estimate"]),
             float(row["KFbeta_total_reading_halfwidth"]), float(row["KHbeta_total_reading_halfwidth"]))
            for row in self.rows
        }
        self.assertEqual(embedded, source)


    def test_scan_distortion_bounds_are_included_by_linear_worst_case_addition(self):
        self.assertEqual(FIGURE_10_13_SCAN_DISTORTION_BOUNDS["KFbeta_pixel_halfwidth"], 10.0)
        self.assertEqual(FIGURE_10_13_SCAN_DISTORTION_BOUNDS["KHbeta_pixel_halfwidth"], 7.0)
        self.assertEqual(FIGURE_10_13_SCAN_DISTORTION_BOUNDS["combination"], "linear_worst_case_addition")
        for row in self.rows:
            self.assertGreater(float(row["KFbeta_total_reading_halfwidth"]), float(row["KFbeta_reading_halfwidth"]))
            self.assertGreater(float(row["KHbeta_total_reading_halfwidth"]), float(row["KHbeta_reading_halfwidth"]))
            self.assertAlmostEqual(
                float(row["KFbeta_total_reading_halfwidth"]),
                float(row["KFbeta_reading_halfwidth"]) + float(row["KFbeta_scan_distortion_halfwidth"]),
                places=8,
            )
            self.assertAlmostEqual(
                float(row["KHbeta_total_reading_halfwidth"]),
                float(row["KHbeta_reading_halfwidth"]) + float(row["KHbeta_scan_distortion_halfwidth"]),
                places=8,
            )

    def test_exact_source_sample_is_reproduced_and_never_released(self):
        point = FIGURE_10_13_KFBETA_SAMPLES["6"][5]
        result = estimate_spur_gear_face_load_factor_from_figure_10_13("6", point[1])
        self.assertAlmostEqual(result.KFbeta_estimate, point[0], places=12)
        self.assertEqual(result.interpolation, "exact_source_estimate")
        self.assertEqual(result.figure_id, "图10-13")
        self.assertEqual((result.printed_page, result.pdf_page), (210, 213))
        self.assertFalse(result.release_eligible)
        self.assertEqual(result.verification_status, "estimate_only")

    def test_inverse_interpolation_matches_adjacent_segment(self):
        points = FIGURE_10_13_KFBETA_SAMPLES["12"]
        p0, p1 = points[4], points[5]
        target = (p0[1] + p1[1]) / 2
        expected = (p0[0] + p1[0]) / 2
        result = estimate_spur_gear_face_load_factor_from_figure_10_13(12, target)
        self.assertAlmostEqual(result.KFbeta_estimate, expected, places=10)
        self.assertEqual(
            result.interpolation,
            "piecewise_linear_inverse_interpolation_between_source_estimates",
        )

    def test_uncertainty_includes_input_khbeta_halfwidth(self):
        point = FIGURE_10_13_KFBETA_SAMPLES["4"][5]
        base = estimate_spur_gear_face_load_factor_from_figure_10_13(4, point[1])
        with_input = estimate_spur_gear_face_load_factor_from_figure_10_13(
            4, point[1], input_KHbeta_uncertainty=0.01
        )
        self.assertGreater(base.value_uncertainty, 0)
        self.assertGreater(with_input.value_uncertainty, base.value_uncertainty)

    def test_domain_and_input_validation_reject_extrapolation(self):
        points = FIGURE_10_13_KFBETA_SAMPLES["3"]
        with self.assertRaisesRegex(ValueError, "extrapolation is prohibited"):
            estimate_spur_gear_face_load_factor_from_figure_10_13("3", points[0][1] - 0.001)
        with self.assertRaisesRegex(ValueError, "extrapolation is prohibited"):
            estimate_spur_gear_face_load_factor_from_figure_10_13("3", points[-1][1] + 0.001)
        for invalid in (0, 5, "nan", True):
            with self.assertRaises(ValueError):
                estimate_spur_gear_face_load_factor_from_figure_10_13(invalid, 1.2)
        for invalid in (0, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                estimate_spur_gear_face_load_factor_from_figure_10_13(6, invalid)


if __name__ == "__main__":
    unittest.main()
