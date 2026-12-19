import unittest

from mechcalc.machine_elements.gear_figure_10_8_kv import (
    select_spur_gear_dynamic_factor_estimate,
)


class TestFigure10_8DynamicFactorEstimate(unittest.TestCase):
    def test_exact_sample_is_source_traced_and_non_release(self):
        result = select_spur_gear_dynamic_factor_estimate(6, 10.0)
        self.assertAlmostEqual(result.dynamic_factor_KV, 1.120)
        self.assertEqual(result.figure_id, "图10-8")
        self.assertEqual(result.printed_page, 207)
        self.assertEqual(result.pdf_page, 210)
        self.assertEqual(result.interpolation, "exact_approximate_chart_sample")
        self.assertTrue(result.is_estimate)
        self.assertFalse(result.release_eligible)

    def test_bounded_linear_interpolation_between_samples(self):
        result = select_spur_gear_dynamic_factor_estimate(6, 7.5)
        self.assertAlmostEqual(result.dynamic_factor_KV, 1.105)
        self.assertEqual(
            result.interpolation,
            "linear_interpolation_between_approximate_chart_samples",
        )
        self.assertFalse(result.release_eligible)

    def test_curve_specific_sample_bounds_reject_extrapolation(self):
        self.assertAlmostEqual(
            select_spur_gear_dynamic_factor_estimate(12, 10.0).dynamic_factor_KV,
            1.760,
        )
        with self.assertRaisesRegex(ValueError, "extrapolation is prohibited"):
            select_spur_gear_dynamic_factor_estimate(12, 10.1)
        with self.assertRaisesRegex(ValueError, "extrapolation is prohibited"):
            select_spur_gear_dynamic_factor_estimate(7, 45.0)

    def test_rejects_unknown_curve_and_invalid_velocity(self):
        for curve in (5, 13, True, 6.0):
            with self.subTest(curve=curve), self.assertRaises(ValueError):
                select_spur_gear_dynamic_factor_estimate(curve, 5.0)
        for velocity in (-0.1, float("inf"), float("nan")):
            with self.subTest(velocity=velocity), self.assertRaises(ValueError):
                select_spur_gear_dynamic_factor_estimate(6, velocity)


if __name__ == "__main__":
    unittest.main()
