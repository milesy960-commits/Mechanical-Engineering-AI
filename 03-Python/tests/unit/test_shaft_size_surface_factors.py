import unittest

from mechcalc.machine_elements.shaft_size_surface_factors import (
    lookup_shaft_bending_size_factor,
    lookup_shaft_torsional_size_factor,
    lookup_steel_surface_quality_factor,
)


class TestShaftSizeAndSurfaceQualityFactors(unittest.TestCase):
    def test_figure_3_2_requires_explicit_approximate_opt_in(self):
        with self.assertRaises(ValueError):
            lookup_shaft_bending_size_factor("circular_icon_section", 50.0)

    def test_figure_3_2_bending_size_factor_lookup(self):
        result = lookup_shaft_bending_size_factor(
            "circular_icon_section", 40.0, allow_approximate=True
        )
        self.assertAlmostEqual(result.value, 0.78)
        self.assertEqual(result.figure_id, "附图3-2")
        self.assertTrue(result.engineering_use_requires_review)

    def test_figure_3_2_rejects_unknown_shape_and_out_of_range_size(self):
        with self.assertRaises(ValueError):
            lookup_shaft_bending_size_factor(
                "unknown", 40.0, allow_approximate=True
            )
        with self.assertRaises(ValueError):
            lookup_shaft_bending_size_factor(
                "square_icon_section", 150.0, allow_approximate=True
            )

    def test_figure_3_3_solid_and_hollow_torsion_size_factors(self):
        solid = lookup_shaft_torsional_size_factor(
            100.0, allow_approximate=True
        )
        hollow = lookup_shaft_torsional_size_factor(
            100.0, hollow_ratio=0.8, allow_approximate=True
        )
        self.assertAlmostEqual(solid.value, 0.78)
        self.assertAlmostEqual(hollow.value, 0.82)
        self.assertEqual(hollow.figure_id, "附图3-3")

    def test_figure_3_3_rejects_unlisted_hollow_ratio(self):
        with self.assertRaises(ValueError):
            lookup_shaft_torsional_size_factor(
                50.0, hollow_ratio=0.75, allow_approximate=True
            )

    def test_figure_3_4_surface_finish_and_beta_tau_approximation(self):
        bending = lookup_steel_surface_quality_factor(
            "ground", 800.0, allow_approximate=True
        )
        torsion = lookup_steel_surface_quality_factor(
            "ground", 800.0, stress_mode="torsion", allow_approximate=True
        )
        self.assertAlmostEqual(bending.value, 0.938)
        self.assertAlmostEqual(torsion.value, bending.value)
        self.assertTrue(torsion.is_textbook_approximation)

    def test_figure_3_4_rejects_unknown_finish_and_strength_range(self):
        with self.assertRaises(ValueError):
            lookup_steel_surface_quality_factor(
                "unknown", 800.0, allow_approximate=True
            )
        with self.assertRaises(ValueError):
            lookup_steel_surface_quality_factor(
                "ground", 1500.0, allow_approximate=True
            )


if __name__ == "__main__":
    unittest.main()
