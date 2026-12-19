import unittest

from mechcalc.machine_elements.rolling_bearings import (
    calculate_bearing_basic_rating_life,
    calculate_bearing_dynamic_equivalent_load,
    calculate_bearing_static_equivalent_load,
    calculate_required_bearing_dynamic_capacity,
    check_bearing_static_capacity,
    select_bearing_load_factor_range,
    select_bearing_static_safety_requirement,
    select_bearing_temperature_factor,
    select_deep_groove_ball_dynamic_factors,
    select_angular_contact_ball_dynamic_factors,
    select_tapered_roller_dynamic_factors,
    select_self_aligning_bearing_dynamic_factors,
)


class TestRollingBearings(unittest.TestCase):
    def test_deep_groove_radial_only_factors(self):
        result = select_deep_groove_ball_dynamic_factors(5000.0, 0.0, 20000.0)
        self.assertEqual((result.X, result.Y), (1.0, 0.0))
        self.assertEqual(result.table_id, "表13-5")

    def test_deep_groove_combined_load_factors_and_interpolation(self):
        result = select_deep_groove_ball_dynamic_factors(1000.0, 500.0, 5000.0)
        self.assertAlmostEqual(result.axial_to_static_capacity_ratio, 0.1)
        self.assertAlmostEqual(result.e_limit, 0.29)
        self.assertAlmostEqual(result.X, 0.56)
        self.assertAlmostEqual(result.Y, 1.5)

    def test_deep_groove_load_below_e_uses_radial_factor_only(self):
        result = select_deep_groove_ball_dynamic_factors(5000.0, 300.0, 10000.0)
        self.assertEqual((result.X, result.Y), (1.0, 0.0))

    def test_dynamic_equivalent_load_and_table13_6_factor_range(self):
        result = calculate_bearing_dynamic_equivalent_load(
            1000.0, 500.0, 0.56, 1.5, 1.2
        )
        self.assertAlmostEqual(result, 1572.0)
        factor_range = select_bearing_load_factor_range("no_or_light_impact")
        self.assertEqual((factor_range.minimum, factor_range.maximum), (1.0, 1.2))

    def test_temperature_factor_table13_4(self):
        self.assertEqual(select_bearing_temperature_factor(100.0), 1.0)
        self.assertEqual(select_bearing_temperature_factor(150.0), 0.9)
        with self.assertRaises(ValueError):
            select_bearing_temperature_factor(160.0)

    def test_basic_rating_life_and_required_capacity_are_inverse(self):
        life = calculate_bearing_basic_rating_life(
            25500.0, 2000.0, 1500.0,
            life_exponent=3.0, temperature_factor=1.0
        )
        required = calculate_required_bearing_dynamic_capacity(
            2000.0, 1500.0, life.basic_rating_life_hours,
            life_exponent=3.0, temperature_factor=1.0
        )
        self.assertAlmostEqual(life.basic_rating_life_million_revolutions,
                               (25500.0 / 2000.0) ** 3)
        self.assertAlmostEqual(required, 25500.0)

    def test_temperature_adjusted_life_uses_adjusted_capacity(self):
        life = calculate_bearing_basic_rating_life(
            25500.0, 2000.0, 1500.0,
            life_exponent=3.0, temperature_factor=0.9
        )
        self.assertAlmostEqual(life.adjusted_dynamic_capacity_n, 22950.0)
        self.assertLess(life.basic_rating_life_hours,
                        calculate_bearing_basic_rating_life(
                            25500.0, 2000.0, 1500.0,
                            life_exponent=3.0, temperature_factor=1.0
                        ).basic_rating_life_hours)

    def test_static_equivalent_load_and_static_safety(self):
        p0 = calculate_bearing_static_equivalent_load(
            3000.0, 1000.0, 0.6, 0.5
        )
        requirement = select_bearing_static_safety_requirement(
            "ball", "normal"
        )
        check = check_bearing_static_capacity(10000.0, p0, requirement)
        self.assertAlmostEqual(p0, 2300.0)
        self.assertAlmostEqual(check.static_safety_factor, 10000.0 / 2300.0)
        self.assertTrue(check.passes)

    def test_static_impact_unknown_requires_strictly_greater_than_threshold(self):
        requirement = select_bearing_static_safety_requirement(
            "roller", "impact", impact_magnitude_known=False
        )
        check = check_bearing_static_capacity(3000.0, 1000.0, requirement)
        self.assertTrue(requirement.strictly_greater)
        self.assertFalse(check.passes)

    def test_angular_contact_ball_variants_use_table13_5_factors(self):
        below = select_angular_contact_ball_dynamic_factors(
            "70000C_15deg", 1000.0, 400.0
        )
        above = select_angular_contact_ball_dynamic_factors(
            "70000C_15deg", 1000.0, 600.0
        )
        self.assertEqual((below.X, below.Y), (1.0, 0.0))
        self.assertEqual((above.X, above.Y), (0.44, 1.19))
        self.assertEqual(above.e_limit, 0.47)

    def test_tapered_roller_factors_require_catalogue_e_and_Y(self):
        below = select_tapered_roller_dynamic_factors(
            1000.0, 300.0, e_limit_from_catalog=0.4, Y_factor_from_catalog=1.6
        )
        above = select_tapered_roller_dynamic_factors(
            1000.0, 600.0, e_limit_from_catalog=0.4, Y_factor_from_catalog=1.6
        )
        self.assertEqual((below.X, below.Y), (1.0, 0.0))
        self.assertEqual((above.X, above.Y), (0.4, 1.6))

    def test_self_aligning_ball_and_spherical_roller_use_manual_values(self):
        ball = select_self_aligning_bearing_dynamic_factors(
            "self_aligning_ball_10000", 1000.0, 600.0,
            e_limit_from_catalog=0.5, Y1_from_catalog=0.8, Y2_from_catalog=1.2
        )
        roller = select_self_aligning_bearing_dynamic_factors(
            "spherical_roller_20000", 1000.0, 600.0,
            e_limit_from_catalog=0.5, Y1_from_catalog=0.9, Y2_from_catalog=1.4
        )
        self.assertEqual((ball.X, ball.Y), (0.65, 1.2))
        self.assertEqual((roller.X, roller.Y), (0.67, 1.4))

    def test_angular_contact_ball_rejects_unknown_variant(self):
        with self.assertRaises(ValueError):
            select_angular_contact_ball_dynamic_factors(
                "unknown", 1000.0, 100.0
            )

    def test_rejects_out_of_table_ratio_and_invalid_loads(self):
        with self.assertRaises(ValueError):
            select_deep_groove_ball_dynamic_factors(1000.0, 100.0, 100000.0)
        with self.assertRaises(ValueError):
            calculate_bearing_dynamic_equivalent_load(-1.0, 0.0, 1.0, 0.0, 1.0)


if __name__ == "__main__":
    unittest.main()
