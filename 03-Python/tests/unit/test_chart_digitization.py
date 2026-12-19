import math
import unittest

from mechcalc.core.chart_digitization import (
    AxisCalibration,
    PiecewiseAxisCalibration,
    digitize_pixel_points,
)


class AxisCalibrationTests(unittest.TestCase):
    def test_linear_axis_forward_inverse_round_trip(self):
        axis = AxisCalibration(10, 110, 0, 200)
        for pixel in (10, 35, 60, 85, 110):
            self.assertAlmostEqual(axis.value_to_pixel(axis.pixel_to_value(pixel)), pixel)

    def test_reversed_linear_axis_for_vertical_chart_coordinate(self):
        axis = AxisCalibration(20, 220, 3.0, 0.5)
        self.assertAlmostEqual(axis.pixel_to_value(20), 3.0)
        self.assertAlmostEqual(axis.pixel_to_value(220), 0.5)
        self.assertAlmostEqual(axis.pixel_to_value(120), 1.75)

    def test_log_axis_uses_logarithmic_interpolation(self):
        axis = AxisCalibration(0, 800, 1e2, 1e10, scale="log10")
        self.assertAlmostEqual(axis.pixel_to_value(400), 1e6)
        self.assertAlmostEqual(axis.value_to_pixel(1e8), 600)

    def test_log_axis_uncertainty_is_local_and_asymmetric(self):
        axis = AxisCalibration(0, 800, 1e2, 1e10, scale="log10")
        error = axis.value_uncertainty_from_pixels(400, 1)
        self.assertGreater(error, 0)
        self.assertAlmostEqual(error / 1e6, 10 ** 0.01 - 1, places=10)

    def test_digitize_points_returns_values_and_pixel_uncertainty(self):
        x_axis = AxisCalibration(0, 800, 1e2, 1e10, "log10")
        y_axis = AxisCalibration(500, 0, 0.7, 3.0)
        points = digitize_pixel_points(((400, 250),), x_axis, y_axis, 1.5)
        self.assertEqual(len(points), 1)
        self.assertAlmostEqual(points[0].x_value, 1e6)
        self.assertAlmostEqual(points[0].y_value, 1.85)
        self.assertGreater(points[0].x_uncertainty, 0)
        self.assertGreater(points[0].y_uncertainty, 0)

    def test_rejects_invalid_axis_calibration(self):
        with self.assertRaisesRegex(ValueError, "distinct"):
            AxisCalibration(10, 10, 1, 2)
        with self.assertRaisesRegex(ValueError, "positive"):
            AxisCalibration(0, 10, 0, 100, "log10")
        with self.assertRaisesRegex(ValueError, "scale"):
            AxisCalibration(0, 10, 1, 2, "ln")

    def test_rejects_invalid_runtime_values(self):
        axis = AxisCalibration(0, 10, 1, 100, "log10")
        with self.assertRaisesRegex(ValueError, "positive"):
            axis.value_to_pixel(0)
        with self.assertRaisesRegex(ValueError, "half_width"):
            axis.value_uncertainty_from_pixels(5, -1)
        with self.assertRaisesRegex(ValueError, "finite"):
            axis.pixel_to_value(math.inf)


    def test_extrapolation_is_rejected_unless_explicitly_enabled(self):
        axis = AxisCalibration(0, 100, 1e2, 1e6, "log10")
        with self.assertRaisesRegex(ValueError, "extrapolation is disabled"):
            axis.pixel_to_value(101)
        with self.assertRaisesRegex(ValueError, "extrapolation is disabled"):
            axis.value_to_pixel(1e7)
        self.assertAlmostEqual(axis.pixel_to_value(101, allow_extrapolation=True), 10 ** 6.04)
        self.assertAlmostEqual(axis.value_to_pixel(1e7, allow_extrapolation=True), 125)

    def test_pixel_uncertainty_cannot_extend_outside_calibrated_axis(self):
        axis = AxisCalibration(0, 100, 0, 10)
        with self.assertRaisesRegex(ValueError, "exceeds calibrated axis"):
            axis.value_uncertainty_from_pixels(0.5, 1)
        with self.assertRaisesRegex(ValueError, "exceeds calibrated axis"):
            axis.value_uncertainty_from_pixels(99.5, 1)


    def test_piecewise_axis_calibration_handles_nonuniform_tick_spacing(self):
        axis = PiecewiseAxisCalibration(
            ((0, 0.7), (30, 0.8), (70, 1.0), (130, 1.4), (200, 2.4), (250, 3.0))
        )
        self.assertAlmostEqual(axis.pixel_to_value(30), 0.8)
        self.assertAlmostEqual(axis.pixel_to_value(100), 1.2)
        self.assertAlmostEqual(axis.value_to_pixel(1.4), 130)
        self.assertAlmostEqual(axis.value_to_pixel(0.9), 50)

    def test_piecewise_log_axis_with_reversed_values(self):
        axis = PiecewiseAxisCalibration(
            ((0, 1e10), (100, 1e8), (250, 1e4)), scale="log10"
        )
        self.assertAlmostEqual(axis.pixel_to_value(50), 1e9)
        self.assertAlmostEqual(axis.value_to_pixel(1e6), 175)

    def test_piecewise_axis_rejects_nonmonotonic_or_duplicate_anchors(self):
        with self.assertRaisesRegex(ValueError, "strictly increasing"):
            PiecewiseAxisCalibration(((0, 1), (20, 2), (10, 3)))
        with self.assertRaisesRegex(ValueError, "strictly monotonic"):
            PiecewiseAxisCalibration(((0, 1), (10, 3), (20, 2)))
        with self.assertRaisesRegex(ValueError, "at least two"):
            PiecewiseAxisCalibration(((0, 1),))

    def test_piecewise_axis_rejects_extrapolation_by_default(self):
        axis = PiecewiseAxisCalibration(((0, 1), (50, 2), (100, 4)))
        with self.assertRaisesRegex(ValueError, "extrapolation is disabled"):
            axis.pixel_to_value(-1)
        with self.assertRaisesRegex(ValueError, "extrapolation is disabled"):
            axis.value_to_pixel(5)
        self.assertGreater(axis.pixel_to_value(-1, allow_extrapolation=True), 0)


    def test_piecewise_extrapolation_uses_correct_end_segment_for_descending_axis(self):
        axis = PiecewiseAxisCalibration(((0, 100), (50, 50), (100, 10)))
        self.assertAlmostEqual(axis.value_to_pixel(150, allow_extrapolation=True), -50)
        self.assertAlmostEqual(axis.value_to_pixel(0, allow_extrapolation=True), 112.5)


if __name__ == "__main__":
    unittest.main()
