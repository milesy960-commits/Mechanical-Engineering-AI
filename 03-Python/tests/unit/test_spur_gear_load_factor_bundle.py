import unittest

from mechcalc.machine_elements.spur_gear_load_factor_bundle import (
    estimate_straight_spur_gear_load_factor_bundle,
)


def valid_inputs():
    return {
        "load_condition": "uniform_steady",
        "prime_mover_class": "electric_motor_or_uniform_turbine",
        "transmission_type": "reducer",
        "hardness_class": "soft",
        "precision_grade": 6,
        "tangential_force_n": 5000.0,
        "face_width_mm": 40.0,
        "pitch_diameter_mm": 200.0,
        "pinion_support_arrangement": "symmetric",
        "curve_C": 6,
        "pitch_line_velocity_m_s": 10.0,
        "b_over_h": "inf",
    }


class SpurGearLoadFactorBundleTests(unittest.TestCase):
    def test_all_five_factor_sources_are_assembled_and_nonrelease_is_preserved(self):
        result = estimate_straight_spur_gear_load_factor_bundle(**valid_inputs())
        self.assertAlmostEqual(result.application_factor.application_factor_KA, 1.0)
        self.assertAlmostEqual(result.dynamic_factor.dynamic_factor_KV, 1.12)
        self.assertAlmostEqual(result.transverse_distribution.KFalpha, 1.0)
        self.assertAlmostEqual(result.transverse_distribution.KHalpha, 1.0)
        self.assertAlmostEqual(result.face_distribution.table_10_4_selection.KHbeta, 1.052)
        self.assertAlmostEqual(
            result.face_distribution.figure_10_13_estimate.KHbeta_input,
            result.face_distribution.table_10_4_selection.KHbeta,
        )
        self.assertAlmostEqual(
            result.bending_load_factor_KF,
            result.application_factor.application_factor_KA
            * result.dynamic_factor.dynamic_factor_KV
            * result.transverse_distribution.KFalpha
            * result.face_distribution.figure_10_13_estimate.KFbeta_estimate,
        )
        self.assertAlmostEqual(
            result.contact_load_factor_KH,
            result.application_factor.application_factor_KA
            * result.dynamic_factor.dynamic_factor_KV
            * result.transverse_distribution.KHalpha
            * result.face_distribution.table_10_4_selection.KHbeta,
        )
        self.assertFalse(result.release_eligible)
        self.assertEqual(result.verification_status, "estimate_only")

    def test_figure_10_8_curve_is_explicit_and_not_guessed_from_precision_grade(self):
        inputs = valid_inputs()
        inputs["curve_C"] = 13
        with self.assertRaisesRegex(ValueError, "curve_C"):
            estimate_straight_spur_gear_load_factor_bundle(**inputs)

    def test_table_10_4_source_anomaly_blocks_the_bundle_by_default(self):
        inputs = valid_inputs()
        inputs.update({
            "hardness_class": "hard",
            "precision_grade": 6,
            "face_width_mm": 160.0,
            "pitch_diameter_mm": 160.0 / 0.6,
            "tangential_force_n": 20000.0,
        })
        with self.assertRaisesRegex(ValueError, "source anomaly"):
            estimate_straight_spur_gear_load_factor_bundle(**inputs)

    def test_lower_bound_application_factor_cannot_guess_table_10_3_boundary(self):
        inputs = valid_inputs()
        inputs.update({
            "load_condition": "severe_impact",
            "prime_mover_class": "single_cylinder_ic_engine",
            "tangential_force_n": 1000.0,
        })
        with self.assertRaisesRegex(ValueError, "may cross the Table 10-3 100 N/mm boundary"):
            estimate_straight_spur_gear_load_factor_bundle(**inputs)

    def test_exact_grid_and_chart_domain_are_still_mandatory(self):
        inputs = valid_inputs()
        inputs["pitch_diameter_mm"] = 180.0  # phi_d=40/180 is not a Table 10-4 grid value
        with self.assertRaisesRegex(ValueError, "φd must be one of"):
            estimate_straight_spur_gear_load_factor_bundle(**inputs)


if __name__ == "__main__":
    unittest.main()
