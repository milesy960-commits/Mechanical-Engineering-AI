"""Tests for estimate-only Figure 10-8 KV curve interpolation."""
import csv
import unittest
from pathlib import Path

from mechcalc.machine_elements.spur_gear_strength import (
    build_spur_gear_dynamic_factor_curve_from_mappings,
    estimate_spur_gear_dynamic_factor_from_curve,
)

ROOT = next(parent for parent in Path(__file__).resolve().parents
            if (parent / "07-Mechanical-Knowledge").is_dir())
DATA = ROOT / "07-Mechanical-Knowledge" / "03-公式数据库"
CSV_PATH = DATA / "齿轮图10-8_KV第二轮目视复核_误差界估读_v1.csv"


def read_rows():
    with CSV_PATH.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


class Figure1008KVDynamicEstimateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = read_rows()

    def test_all_seven_grade_curves_build_from_provenance_complete_rows(self):
        self.assertEqual(len(self.rows), 49)
        for grade in range(6, 13):
            curve = build_spur_gear_dynamic_factor_curve_from_mappings(
                self.rows, precision_grade_C=grade
            )
            self.assertEqual(curve.precision_grade_C, grade)
            self.assertEqual(curve.figure_id, "图10-8")
            self.assertEqual(curve.printed_page, 207)
            self.assertEqual(curve.pdf_page, 210)
            self.assertEqual(curve.verification_status, "estimate_only")

    def test_interpolation_preserves_grade_provenance_and_uncertainty(self):
        curve = build_spur_gear_dynamic_factor_curve_from_mappings(
            self.rows, precision_grade_C=8
        )
        result = estimate_spur_gear_dynamic_factor_from_curve(curve, 12.5)
        self.assertEqual(result.precision_grade_C, 8)
        self.assertEqual(result.curve_id, "C=8")
        self.assertEqual(result.pitch_line_velocity_m_s, 12.5)
        self.assertGreater(result.dynamic_factor_KV, 1.28)
        self.assertLess(result.dynamic_factor_KV, 1.345)
        self.assertEqual(result.value_uncertainty, 0.02)
        self.assertEqual(result.verification_status, "estimate_only")
        self.assertEqual(result.approval_reference, "")
        self.assertFalse(result.is_extrapolated)

    def test_curve_domain_is_enforced_without_extrapolation(self):
        curve = build_spur_gear_dynamic_factor_curve_from_mappings(
            self.rows, precision_grade_C=12
        )
        with self.assertRaisesRegex(ValueError, "extrapolation is disabled"):
            estimate_spur_gear_dynamic_factor_from_curve(curve, 15.0)
        c6 = build_spur_gear_dynamic_factor_curve_from_mappings(
            self.rows, precision_grade_C=6
        )
        with self.assertRaisesRegex(ValueError, "extrapolation is disabled"):
            estimate_spur_gear_dynamic_factor_from_curve(c6, 55.0)

    def test_invalid_grade_and_invalid_velocity_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "integer from 6 through 12"):
            build_spur_gear_dynamic_factor_curve_from_mappings(
                self.rows, precision_grade_C=13
            )
        curve = build_spur_gear_dynamic_factor_curve_from_mappings(
            self.rows, precision_grade_C=7
        )
        with self.assertRaisesRegex(ValueError, "finite and >= 0"):
            estimate_spur_gear_dynamic_factor_from_curve(curve, -1.0)

    def test_every_curve_remains_monotonic_and_estimate_only(self):
        for grade in range(6, 13):
            curve = build_spur_gear_dynamic_factor_curve_from_mappings(
                self.rows, precision_grade_C=grade
            )
            velocities = curve.trace.x_values
            factors = curve.trace.y_values
            self.assertTrue(all(a < b for a, b in zip(velocities, velocities[1:])))
            self.assertTrue(all(a < b for a, b in zip(factors, factors[1:])))
            self.assertTrue(all(u == 0.02 for u in curve.trace.y_uncertainties))


if __name__ == "__main__":
    unittest.main()
