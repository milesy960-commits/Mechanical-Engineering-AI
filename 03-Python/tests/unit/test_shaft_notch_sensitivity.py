import unittest

from mechcalc.machine_elements.shaft_notch_sensitivity import (
    lookup_steel_notch_sensitivity_q,
)


class TestSteelNotchSensitivityQCurve(unittest.TestCase):
    def test_requires_explicit_acceptance_of_digitized_estimate(self):
        with self.assertRaises(ValueError):
            lookup_steel_notch_sensitivity_q("bending", 1400.0, 1.0)

    def test_q_sigma_exact_curve_point(self):
        result = lookup_steel_notch_sensitivity_q(
            "bending", 1400.0, 4.0, allow_approximate=True
        )
        expected = 1.0 - (63.0 - 48.0) / 812.0
        self.assertAlmostEqual(result.q, expected)
        self.assertEqual(result.figure_id, "附图3-1")
        self.assertEqual(result.printed_page, 45)
        self.assertTrue(result.engineering_use_requires_review)

    def test_q_tau_parenthesized_strength_mapping(self):
        result = lookup_steel_notch_sensitivity_q(
            "torsion", 840.0, 2.0, allow_approximate=True
        )
        expected = 1.0 - (127.75 - 48.0) / 812.0
        self.assertAlmostEqual(result.q, expected)

    def test_piecewise_linear_interpolation(self):
        a = lookup_steel_notch_sensitivity_q(
            "bending", 700.0, 1.5625, allow_approximate=True
        )
        b = lookup_steel_notch_sensitivity_q(
            "bending", 700.0, 1.8125, allow_approximate=True
        )
        mid = lookup_steel_notch_sensitivity_q(
            "bending", 700.0, 1.6875, allow_approximate=True
        )
        self.assertAlmostEqual(mid.q, (a.q + b.q) / 2.0)

    def test_rejects_unlisted_strength_and_radius_outside_figure(self):
        with self.assertRaises(ValueError):
            lookup_steel_notch_sensitivity_q(
                "bending", 840.0, 1.0, allow_approximate=True
            )
        with self.assertRaises(ValueError):
            lookup_steel_notch_sensitivity_q(
                "torsion", 700.0, 1.0, allow_approximate=True
            )
        with self.assertRaises(ValueError):
            lookup_steel_notch_sensitivity_q(
                "bending", 980.0, 4.01, allow_approximate=True
            )


if __name__ == "__main__":
    unittest.main()
