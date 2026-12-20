import unittest

from mechcalc.machine_elements.gear_face_load_factor_chain import (
    estimate_spur_gear_face_load_factors_from_table_10_4_and_figure_10_13,
)


class SpurGearFaceLoadFactorChainTests(unittest.TestCase):
    def test_exact_table_cell_feeds_figure_10_13_inverse_lookup(self):
        result = estimate_spur_gear_face_load_factors_from_table_10_4_and_figure_10_13(
            b_over_h="inf",
            face_width_coefficient_phi_d=0.2,
            face_width_mm=40,
            hardness_class="soft",
            pinion_support_arrangement="symmetric",
            precision_grade=6,
        )
        self.assertAlmostEqual(result.table_10_4_selection.KHbeta, 1.052)
        self.assertEqual(result.table_10_4_selection.table_id, "表10-4")
        self.assertEqual(result.figure_10_13_estimate.figure_id, "图10-13")
        self.assertAlmostEqual(
            result.figure_10_13_estimate.KHbeta_input,
            result.table_10_4_selection.KHbeta,
        )
        self.assertGreater(result.figure_10_13_estimate.KFbeta_estimate, 0)
        self.assertFalse(result.release_eligible)
        self.assertFalse(result.figure_10_13_estimate.release_eligible)

    def test_known_table_10_4_anomaly_is_blocked_before_figure_lookup(self):
        with self.assertRaisesRegex(ValueError, "source anomaly"):
            estimate_spur_gear_face_load_factors_from_table_10_4_and_figure_10_13(
                b_over_h="inf",
                face_width_coefficient_phi_d=0.6,
                face_width_mm=160,
                hardness_class="hard",
                pinion_support_arrangement="symmetric",
                precision_grade=6,
            )

    def test_explicit_anomaly_override_does_not_remove_nonrelease_gate(self):
        result = estimate_spur_gear_face_load_factors_from_table_10_4_and_figure_10_13(
            b_over_h="inf",
            face_width_coefficient_phi_d=0.6,
            face_width_mm=160,
            hardness_class="hard",
            pinion_support_arrangement="symmetric",
            precision_grade=6,
            allow_source_anomaly=True,
        )
        self.assertTrue(result.table_10_4_selection.is_source_anomaly)
        self.assertFalse(result.release_eligible)
        self.assertEqual(result.verification_status, "estimate_only")

    def test_invalid_exact_grid_input_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "must be one of"):
            estimate_spur_gear_face_load_factors_from_table_10_4_and_figure_10_13(
                b_over_h="inf",
                face_width_coefficient_phi_d=0.3,
                face_width_mm=40,
                hardness_class="soft",
                pinion_support_arrangement="symmetric",
                precision_grade=6,
            )


if __name__ == "__main__":
    unittest.main()
