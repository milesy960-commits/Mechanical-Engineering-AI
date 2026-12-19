import unittest

from mechcalc.core.chart_digitization import MonotoneCurveTrace


class MonotoneCurveTraceTests(unittest.TestCase):
    def test_two_point_trace_is_linear_and_exact_at_anchors(self):
        curve = MonotoneCurveTrace(
            x_values=(0.0, 10.0),
            y_values=(2.0, 12.0),
            y_uncertainties=(0.2, 0.4),
        )
        self.assertAlmostEqual(curve.value_at(0.0), 2.0)
        self.assertAlmostEqual(curve.value_at(5.0), 7.0)
        self.assertAlmostEqual(curve.value_at(10.0), 12.0)
        self.assertAlmostEqual(curve.uncertainty_at(5.0), 0.3)

    def test_nonuniform_monotone_trace_preserves_shape_without_overshoot(self):
        curve = MonotoneCurveTrace(
            x_values=(0.0, 1.0, 3.0, 7.0),
            y_values=(1.0, 1.2, 2.8, 3.0),
            y_uncertainties=(0.02, 0.03, 0.04, 0.05),
        )
        for left, right in zip(curve.x_values, curve.x_values[1:]):
            samples = [curve.value_at(left + (right - left) * i / 20) for i in range(21)]
            self.assertTrue(all(a <= b for a, b in zip(samples, samples[1:])))
            self.assertGreaterEqual(min(samples), curve.y_values[curve.x_values.index(left)] - 1e-12)
            self.assertLessEqual(max(samples), curve.y_values[curve.x_values.index(right)] + 1e-12)

    def test_decreasing_fatigue_factor_curve_remains_monotone(self):
        curve = MonotoneCurveTrace(
            x_values=(1.0, 2.0, 4.0, 8.0),
            y_values=(1.8, 1.4, 1.1, 0.9),
            y_uncertainties=(0.03, 0.04, 0.05, 0.06),
        )
        values = [curve.value_at(1.0 + 7.0 * i / 100) for i in range(101)]
        self.assertTrue(all(a >= b for a, b in zip(values, values[1:])))
        self.assertAlmostEqual(curve.value_at(8.0), 0.9)

    def test_extrapolation_is_rejected_by_default(self):
        curve = MonotoneCurveTrace((0.0, 1.0), (1.0, 2.0), (0.1, 0.1))
        with self.assertRaisesRegex(ValueError, "extrapolation is disabled"):
            curve.value_at(-0.01)
        with self.assertRaisesRegex(ValueError, "extrapolation is disabled"):
            curve.value_at(1.01)
        self.assertTrue(curve.value_at(-0.01, allow_extrapolation=True) < 1.0)

    def test_invalid_trace_inputs_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "equal length"):
            MonotoneCurveTrace((0.0, 1.0), (1.0,), (0.1, 0.1))
        with self.assertRaisesRegex(ValueError, "strictly increasing"):
            MonotoneCurveTrace((0.0, 0.0), (1.0, 2.0), (0.1, 0.1))
        with self.assertRaisesRegex(ValueError, "strictly monotonic"):
            MonotoneCurveTrace((0.0, 1.0, 2.0), (1.0, 2.0, 1.5), (0.1, 0.1, 0.1))
        with self.assertRaisesRegex(ValueError, "must be >= 0"):
            MonotoneCurveTrace((0.0, 1.0), (1.0, 2.0), (0.1, -0.1))


if __name__ == "__main__":
    unittest.main()
