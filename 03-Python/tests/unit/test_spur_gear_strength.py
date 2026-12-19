import math
import unittest

from mechcalc.machine_elements.gear_table_10_4 import (
    select_spur_gear_face_load_distribution_factor,
)
from mechcalc.machine_elements.gear_table_10_4_data import TABLE_10_4_KHBETA

from mechcalc.machine_elements.spur_gear_strength import (
    calculate_spur_gear_bending_contact_ratio_factor,
    calculate_spur_gear_stress_cycles,
    calculate_spur_gear_allowable_fatigue_stress,
    calculate_spur_gear_bending_load_factor,
    calculate_spur_gear_bending_stress,
    calculate_spur_gear_contact_ratio_factor,
    calculate_spur_gear_contact_load_factor,
    calculate_spur_gear_contact_stress,
    calculate_spur_gear_elastic_coefficient,
    calculate_spur_gear_force_components,
    calculate_spur_gear_transverse_contact_ratio,
    calculate_spur_gear_geometry_factors,
    calculate_spur_gear_pair_stresses_from_geometry,
    select_spur_gear_transverse_load_distribution_factor,
    calculate_spur_gear_load_factor,
    calculate_spur_gear_zone_factor,
    design_spur_gear_module_from_bending,
    design_spur_gear_pitch_diameter_from_contact,
    evaluate_spur_gear_strength,
    select_spur_gear_application_factor,
    select_spur_gear_tooth_form_factors,
)


class TestStraightSpurGearStrength(unittest.TestCase):
    def test_table_10_2_application_factor_lookup(self):
        uniform = select_spur_gear_application_factor(
            "uniform_steady", "electric_motor_or_uniform_turbine", "reducer"
        )
        slight = select_spur_gear_application_factor(
            "slight_impact", "electric_motor_or_uniform_turbine", "reducer"
        )
        medium = select_spur_gear_application_factor(
            "medium_impact", "multi_cylinder_ic_engine", "reducer"
        )
        self.assertEqual(uniform.application_factor_KA, 1.00)
        self.assertEqual(slight.application_factor_KA, 1.25)
        self.assertEqual(medium.application_factor_KA, 1.75)
        self.assertEqual(uniform.table_id, "表10-2")

    def test_table_10_2_speed_increaser_multiplier_and_lower_bound(self):
        result = select_spur_gear_application_factor(
            "slight_impact", "electric_motor_or_uniform_turbine", "speed_increasing"
        )
        self.assertAlmostEqual(result.application_factor_KA, 1.375)
        severe = select_spur_gear_application_factor(
            "severe_impact", "single_cylinder_ic_engine", "reducer"
        )
        self.assertEqual(severe.application_factor_KA, 2.25)
        self.assertTrue(severe.is_lower_bound)
        self.assertIn("or greater", severe.notes)

    def test_table_10_2_rejects_unknown_conditions(self):
        with self.assertRaises(ValueError):
            select_spur_gear_application_factor(
                "unknown", "electric_motor_or_uniform_turbine", "reducer"
            )
        with self.assertRaises(ValueError):
            select_spur_gear_application_factor(
                "uniform_steady", "unknown", "reducer"
            )
        with self.assertRaises(ValueError):
            select_spur_gear_application_factor(
                "uniform_steady", "electric_motor_or_uniform_turbine", "unknown"
            )

    def test_geometry_derived_transverse_contact_ratio(self):
        result = calculate_spur_gear_transverse_contact_ratio(
            module_mm=3.0, pinion_tooth_count=20, gear_tooth_count=60
        )
        self.assertGreater(result.transverse_contact_ratio, 1.0)
        self.assertLess(result.transverse_contact_ratio, 2.0)
        self.assertAlmostEqual(result.working_pressure_angle_deg, 20.0)
        self.assertAlmostEqual(
            result.transverse_contact_ratio,
            result.path_of_contact_mm / result.base_pitch_mm,
        )
        self.assertEqual(result.verification_status, "formula page cross-check pending")

    def test_contact_ratio_with_profile_shift_and_center_distance(self):
        result = calculate_spur_gear_transverse_contact_ratio(
            3.0, 20, 60,
            pinion_profile_shift_coefficient=0.15,
            gear_profile_shift_coefficient=-0.15,
            working_center_distance_mm=120.0,
        )
        self.assertGreater(result.transverse_contact_ratio, 0.0)
        self.assertAlmostEqual(result.working_pressure_angle_deg, 20.0)

    def test_contact_ratio_rejects_impossible_geometry(self):
        with self.assertRaises(ValueError):
            calculate_spur_gear_transverse_contact_ratio(3.0, 20, 60, working_center_distance_mm=100.0)
        with self.assertRaises(ValueError):
            calculate_spur_gear_transverse_contact_ratio(3.0, 20, 60, addendum_coefficient=0.0)

    def test_geometry_factors_are_connected_to_strength_equations(self):
        result = calculate_spur_gear_geometry_factors(3.0, 20, 60)
        epsilon = result.geometry.transverse_contact_ratio
        self.assertAlmostEqual(
            result.bending_contact_ratio_factor_Yepsilon,
            0.25 + 0.75 / epsilon,
        )
        expected_zepsilon = 1.0 if epsilon < 2.0 else math.sqrt((4.0 - epsilon) / 3.0)
        self.assertAlmostEqual(result.contact_ratio_factor_Zepsilon, expected_zepsilon)
        self.assertEqual(result.bending_formula_id, "式(10-5)")
        self.assertEqual(result.contact_formula_id, "式(10-9)")

    def test_geometry_factor_wrapper_preserves_shift_and_center_distance(self):
        result = calculate_spur_gear_geometry_factors(
            3.0, 20, 60,
            pinion_profile_shift_coefficient=0.1,
            gear_profile_shift_coefficient=-0.1,
            working_center_distance_mm=120.0,
        )
        self.assertGreater(result.geometry.transverse_contact_ratio, 0.0)

    def test_geometry_connected_pair_stress_pipeline(self):
        result = calculate_spur_gear_pair_stresses_from_geometry(
            torque_nmm=200000.0,
            module_mm=3.0,
            pinion_tooth_count=20,
            gear_tooth_count=60,
            face_width_mm=60.0,
            bending_load_factor_KF=1.5,
            contact_load_factor_KH=1.6,
            elastic_coefficient_ZE_mpa_sqrt=189.8,
        )
        self.assertAlmostEqual(result.pinion_pitch_diameter_mm, 60.0)
        self.assertAlmostEqual(result.gear_ratio, 3.0)
        self.assertGreater(result.bending_stress_mpa, 0.0)
        self.assertGreater(result.contact_stress_mpa, 0.0)
        self.assertEqual(result.geometry_factors.geometry.transverse_contact_ratio,
                         result.geometry_factors.geometry.path_of_contact_mm /
                         result.geometry_factors.geometry.base_pitch_mm)
        self.assertEqual(result.bending_formula_id, "式(10-4)")
        self.assertEqual(result.contact_formula_id, "式(10-10)")
        self.assertIn("explicit inputs", result.verification_status)

    def test_geometry_connected_pipeline_rejects_unverified_tooth_form_factor_scope(self):
        common = dict(
            torque_nmm=200000.0,
            module_mm=3.0,
            pinion_tooth_count=20,
            gear_tooth_count=60,
            face_width_mm=60.0,
            bending_load_factor_KF=1.5,
            contact_load_factor_KH=1.6,
            elastic_coefficient_ZE_mpa_sqrt=189.8,
        )
        with self.assertRaisesRegex(ValueError, "20-degree"):
            calculate_spur_gear_pair_stresses_from_geometry(**common, pressure_angle_deg=25.0)
        with self.assertRaisesRegex(ValueError, "profile-shifted"):
            calculate_spur_gear_pair_stresses_from_geometry(
                **common, pinion_profile_shift_coefficient=0.1
            )
        with self.assertRaisesRegex(ValueError, "must exceed"):
            calculate_spur_gear_pair_stresses_from_geometry(
                **{**common, "pinion_tooth_count": 60, "gear_tooth_count": 20}
            )

    def test_geometry_connected_pair_pipeline_rejects_noninteger_or_undersized_teeth(self):
        with self.assertRaises(ValueError):
            calculate_spur_gear_pair_stresses_from_geometry(
                200000.0, 3.0, 16, 60, 60.0, 1.5, 1.6, 189.8
            )
        with self.assertRaises(ValueError):
            calculate_spur_gear_pair_stresses_from_geometry(
                200000.0, 3.0, 20, 60.5, 60.0, 1.5, 1.6, 189.8
            )

    def test_table_10_3_hard_tooth_spur_gear_exact_rows(self):
        self.assertEqual(select_spur_gear_transverse_load_distribution_factor("hard", 5, 100).KHalpha, 1.0)
        self.assertEqual(select_spur_gear_transverse_load_distribution_factor("hard", 6, 150).KFalpha, 1.0)
        self.assertEqual(select_spur_gear_transverse_load_distribution_factor("hard", 7, 150).KHalpha, 1.1)
        self.assertEqual(select_spur_gear_transverse_load_distribution_factor("hard", 8, 150).KHalpha, 1.2)
        self.assertEqual(select_spur_gear_transverse_load_distribution_factor("hard", 7, 150, gear_type="helical").KHalpha, 1.2)
        self.assertEqual(select_spur_gear_transverse_load_distribution_factor("hard", 8, 150, gear_type="helical").KFalpha, 1.4)

    def test_table_10_3_nonhard_spur_gear_exact_rows(self):
        self.assertEqual(select_spur_gear_transverse_load_distribution_factor("soft", 5, 100).KHalpha, 1.0)
        self.assertEqual(select_spur_gear_transverse_load_distribution_factor("soft", 7, 120).KFalpha, 1.0)
        self.assertEqual(select_spur_gear_transverse_load_distribution_factor("soft", 8, 120).KHalpha, 1.1)
        self.assertEqual(select_spur_gear_transverse_load_distribution_factor("soft", 6, 120, gear_type="helical").KHalpha, 1.1)
        self.assertEqual(select_spur_gear_transverse_load_distribution_factor("soft", 8, 120, gear_type="helical").KFalpha, 1.4)

    def test_table_10_3_low_load_is_explicit_lower_bound(self):
        result = select_spur_gear_transverse_load_distribution_factor("hard", 5, 99.9)
        self.assertEqual(result.KHalpha, 1.2)
        self.assertTrue(result.is_lower_bound)
        self.assertIn("lower bound", result.notes)
        soft = select_spur_gear_transverse_load_distribution_factor("soft", 8, 99.9)
        self.assertEqual(soft.KFalpha, 1.2)
        helical = select_spur_gear_transverse_load_distribution_factor("hard", 6, 99.9, gear_type="helical")
        self.assertEqual(helical.KHalpha, 1.4)
        self.assertTrue(helical.is_lower_bound)
        with self.assertRaisesRegex(ValueError, "grade 5 or lower precision"):
            select_spur_gear_transverse_load_distribution_factor("soft", 4, 99.9)

    def test_table_10_3_rejects_unsupported_or_incomplete_conditions(self):
        with self.assertRaises(ValueError):
            select_spur_gear_transverse_load_distribution_factor("hard", 9, 120)
        with self.assertRaises(ValueError):
            select_spur_gear_transverse_load_distribution_factor("hard", 4, 99)
        with self.assertRaises(ValueError):
            select_spur_gear_transverse_load_distribution_factor("hard", 7, 120, gear_type="invalid")
        with self.assertRaises(ValueError):
            select_spur_gear_transverse_load_distribution_factor("soft", 7, 0)

    def test_spur_gear_force_components(self):
        result = calculate_spur_gear_force_components(200000.0, 100.0, 20.0)
        self.assertAlmostEqual(result.tangential_force_n, 4000.0)
        self.assertAlmostEqual(result.radial_force_n, 4000.0 * math.tan(math.radians(20)))
        self.assertAlmostEqual(result.normal_force_n, 4000.0 / math.cos(math.radians(20)))
        self.assertEqual(result.axial_force_n, 0.0)

    def test_gear_load_factor_product(self):
        result = calculate_spur_gear_load_factor(1.25, 1.10, 1.05, 1.15)
        self.assertAlmostEqual(result, 1.25 * 1.10 * 1.05 * 1.15)

    def test_bending_and_contact_load_factors_are_distinct(self):
        kf = calculate_spur_gear_bending_load_factor(1.25, 1.10, 1.05, 1.15)
        kh = calculate_spur_gear_contact_load_factor(1.25, 1.10, 1.03, 1.20)
        self.assertAlmostEqual(kf, 1.25 * 1.10 * 1.05 * 1.15)
        self.assertAlmostEqual(kh, 1.25 * 1.10 * 1.03 * 1.20)
        self.assertNotAlmostEqual(kf, kh)

    def test_table_10_5_tooth_form_factors_exact_rows(self):
        result = select_spur_gear_tooth_form_factors(20)
        self.assertEqual(result.tooth_form_factor_YFa, 2.80)
        self.assertEqual(result.stress_correction_factor_YSa, 1.55)
        self.assertEqual(result.table_id, "表10-5")

    def test_table_10_5_interpolation_between_rows(self):
        result = select_spur_gear_tooth_form_factors(32.5)
        self.assertAlmostEqual(result.tooth_form_factor_YFa, 2.485)
        self.assertAlmostEqual(result.stress_correction_factor_YSa, 1.6375)
        self.assertEqual(result.interpolation, "linear_interpolation_between_table_rows")

    def test_table_10_5_rejects_out_of_range_tooth_count(self):
        with self.assertRaises(ValueError):
            select_spur_gear_tooth_form_factors(16)
        with self.assertRaises(ValueError):
            select_spur_gear_tooth_form_factors(201)

    def test_zone_factor_and_elastic_coefficient(self):
        expected_zh = math.sqrt(
            2.0 / (math.cos(math.radians(20)) * math.sin(math.radians(20)))
        )
        self.assertAlmostEqual(calculate_spur_gear_zone_factor(20), expected_zh)
        ze = calculate_spur_gear_elastic_coefficient(206000, 0.3, 206000, 0.3)
        self.assertAlmostEqual(ze, 189.8, delta=0.1)

    def test_contact_and_bending_ratio_factors(self):
        self.assertEqual(calculate_spur_gear_contact_ratio_factor(1.8), 1.0)
        self.assertAlmostEqual(
            calculate_spur_gear_contact_ratio_factor(2.5),
            math.sqrt((4.0 - 2.5) / 3.0),
        )
        self.assertAlmostEqual(
            calculate_spur_gear_bending_contact_ratio_factor(1.5), 0.75
        )
        with self.assertRaises(ValueError):
            calculate_spur_gear_contact_ratio_factor(4.1)

    def test_bending_module_design_equation_inverts_stress_equation(self):
        m = design_spur_gear_module_from_bending(
            torque_nmm=200000.0,
            pinion_tooth_count=20,
            face_width_coefficient_phi_d=1.0,
            bending_load_factor_KF=1.5,
            tooth_form_factor_YFa=2.8,
            stress_correction_factor_YSa=1.55,
            bending_contact_ratio_factor_Yepsilon=0.75,
            allowable_bending_stress_mpa=180.0,
        )
        stress = calculate_spur_gear_bending_stress(
            torque_nmm=200000.0,
            module_mm=m,
            pinion_tooth_count=20,
            face_width_mm=m * 20,
            bending_load_factor_KF=1.5,
            tooth_form_factor_YFa=2.8,
            stress_correction_factor_YSa=1.55,
            bending_contact_ratio_factor_Yepsilon=0.75,
        )
        self.assertAlmostEqual(stress, 180.0, places=8)

    def test_contact_diameter_design_equation_inverts_stress_equation(self):
        d1 = design_spur_gear_pitch_diameter_from_contact(
            torque_nmm=200000.0,
            gear_ratio=3.0,
            face_width_coefficient_phi_d=1.0,
            contact_load_factor_KH=1.5,
            zone_factor_ZH=2.5,
            elastic_coefficient_ZE=189.8,
            contact_ratio_factor_Zepsilon=1.0,
            allowable_contact_stress_mpa=550.0,
        )
        stress = calculate_spur_gear_contact_stress(
            torque_nmm=200000.0,
            pinion_pitch_diameter_mm=d1,
            gear_ratio=3.0,
            face_width_mm=d1,
            contact_load_factor_KH=1.5,
            zone_factor_ZH=2.5,
            elastic_coefficient_ZE=189.8,
            contact_ratio_factor_Zepsilon=1.0,
        )
        self.assertAlmostEqual(stress, 550.0, places=8)

    def test_strength_evaluation(self):
        result = evaluate_spur_gear_strength(
            160.0, 180.0, stress_mode="bending",
            formula_id="式(10-4)", printed_page=212, pdf_page=215
        )
        self.assertTrue(result.passes)
        self.assertAlmostEqual(result.safety_ratio, 1.125)
        failed = evaluate_spur_gear_strength(
            600.0, 550.0, stress_mode="contact",
            formula_id="式(10-10)", printed_page=214, pdf_page=217
        )
        self.assertFalse(failed.passes)

    def test_rejects_invalid_geometry_and_coefficients(self):
        with self.assertRaises(ValueError):
            calculate_spur_gear_force_components(200000, 0, 20)
        with self.assertRaises(ValueError):
            calculate_spur_gear_bending_stress(
                200000, 0, 20, 60, 1.5, 2.8, 1.55, 0.75
            )
        with self.assertRaises(ValueError):
            calculate_spur_gear_contact_stress(
                200000, 100, 3, 0, 1.5, 2.5, 189.8, 1.0
            )


    def test_table_10_4_exact_grid_lookup_and_source_provenance(self):
        result = select_spur_gear_face_load_distribution_factor(
            face_width_coefficient_phi_d=0.2,
            face_width_mm=40,
            hardness_class="soft",
            pinion_support_arrangement="symmetric",
            precision_grade=6,
        )
        self.assertEqual(result.KHbeta, 1.052)
        self.assertEqual(result.table_id, "表10-4")
        self.assertEqual(result.printed_page, 209)
        self.assertEqual(result.pdf_page, 212)
        self.assertEqual(result.interpolation, "exact_grid_only")
        self.assertFalse(result.is_source_anomaly)
        self.assertEqual(len(TABLE_10_4_KHBETA), 30)
        self.assertTrue(all(len(values) == 15 for values in TABLE_10_4_KHBETA.values()))

    def test_table_10_4_support_hardness_and_grade_column_mapping(self):
        soft_cantilever = select_spur_gear_face_load_distribution_factor(
            0.8, 40, "soft", "cantilever", 8
        )
        hard_cantilever = select_spur_gear_face_load_distribution_factor(
            1.2, 200, "hard", "cantilever", 6
        )
        hard_asymmetric = select_spur_gear_face_load_distribution_factor(
            0.4, 120, "hard", "asymmetric", 5
        )
        self.assertEqual(soft_cantilever.KHbeta, 1.644)
        self.assertEqual(hard_cantilever.KHbeta, 5.791)
        self.assertEqual(hard_asymmetric.KHbeta, 1.108)

    def test_table_10_4_rejects_out_of_grid_and_inapplicable_inputs(self):
        invalid = [
            (0.3, 40, "soft", "symmetric", 6),
            (0.2, 100, "soft", "symmetric", 6),
            (0.2, 40, "unknown", "symmetric", 6),
            (0.2, 40, "soft", "unknown", 6),
            (0.2, 40, "soft", "symmetric", 5),
        ]
        for args in invalid:
            with self.subTest(args=args), self.assertRaises(ValueError):
                select_spur_gear_face_load_distribution_factor(*args)

    def test_table_10_4_source_anomalies_are_blocked_by_default(self):
        anomalies = [
            (0.6, 160, "hard", "symmetric", 6, 1.690),
            (0.8, 200, "soft", "cantilever", 8, 1.639),
            (1.0, 80, "hard", "asymmetric", 5, 1.469),
        ]
        for phi, width, hardness, support, grade, printed_value in anomalies:
            with self.subTest(phi=phi, width=width, support=support), self.assertRaisesRegex(ValueError, "source anomaly"):
                select_spur_gear_face_load_distribution_factor(
                    phi, width, hardness, support, grade
                )
            result = select_spur_gear_face_load_distribution_factor(
                phi, width, hardness, support, grade, allow_source_anomaly=True
            )
            self.assertEqual(result.KHbeta, printed_value)
            self.assertTrue(result.is_source_anomaly)



    def test_gear_stress_cycles_textbook_equation_10_15(self):
        cycles = calculate_spur_gear_stress_cycles(1500.0, 1.0, 12000.0)
        self.assertEqual(cycles, 1_080_000_000.0)
        self.assertAlmostEqual(
            calculate_spur_gear_stress_cycles(750.0, 2.0, 1000.0),
            90_000_000.0,
        )

    def test_allowable_gear_fatigue_stress_textbook_equation_10_14(self):
        bending = calculate_spur_gear_allowable_fatigue_stress(
            300.0, 0.9, 1.5, stress_mode="bending"
        )
        contact = calculate_spur_gear_allowable_fatigue_stress(
            1000.0, 0.95, 1.0, stress_mode="contact"
        )
        self.assertAlmostEqual(bending.allowable_stress_mpa, 180.0)
        self.assertAlmostEqual(contact.allowable_stress_mpa, 950.0)
        self.assertEqual(bending.formula_id, "式(10-14)")
        self.assertEqual(bending.printed_page, 218)
        self.assertEqual(bending.pdf_page, 221)

    def test_allowable_gear_fatigue_stress_rejects_low_safety_factor(self):
        with self.assertRaisesRegex(ValueError, ">= 1.5"):
            calculate_spur_gear_allowable_fatigue_stress(
                300.0, 0.9, 1.49, stress_mode="bending"
            )
        with self.assertRaisesRegex(ValueError, ">= 1.0"):
            calculate_spur_gear_allowable_fatigue_stress(
                1000.0, 0.95, 0.99, stress_mode="contact"
            )
        with self.assertRaises(ValueError):
            calculate_spur_gear_allowable_fatigue_stress(
                300.0, 0.9, 1.5, stress_mode="unknown"
            )

    def test_gear_stress_cycles_reject_invalid_inputs(self):
        for args in ((0, 1, 100), (1000, 0, 100), (1000, 1, -1)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                calculate_spur_gear_stress_cycles(*args)



    def test_table_10_3_all_supported_hard_and_soft_spur_rows(self):
        expected = {
            ("hard", 5): 1.0,
            ("hard", 6): 1.0,
            ("hard", 7): 1.1,
            ("hard", 8): 1.2,
            ("soft", 5): 1.0,
            ("soft", 6): 1.0,
            ("soft", 7): 1.0,
            ("soft", 8): 1.1,
        }
        for (hardness, grade), value in expected.items():
            with self.subTest(hardness=hardness, grade=grade):
                result = select_spur_gear_transverse_load_distribution_factor(
                    hardness, grade, 100.0
                )
                self.assertEqual(result.KHalpha, value)
                self.assertEqual(result.KFalpha, value)
                self.assertFalse(result.is_lower_bound)
                self.assertEqual(result.printed_page, 207)
                self.assertEqual(result.pdf_page, 210)

    def test_table_10_3_load_threshold_and_lower_bound_scope(self):
        at_threshold = select_spur_gear_transverse_load_distribution_factor(
            "hard", 5, 100.0
        )
        below_threshold = select_spur_gear_transverse_load_distribution_factor(
            "hard", 5, 99.999
        )
        self.assertFalse(at_threshold.is_lower_bound)
        self.assertTrue(below_threshold.is_lower_bound)
        with self.assertRaises(ValueError):
            select_spur_gear_transverse_load_distribution_factor(
                "hard", 4, 99.999
            )
        # Non-hard spur low-load row is a source lower bound, not a final value.
        soft_low_load = select_spur_gear_transverse_load_distribution_factor(
            "soft", 8, 99.999
        )
        self.assertTrue(soft_low_load.is_lower_bound)
        self.assertIn("lower bound", soft_low_load.notes)

    def test_table_10_3_rejects_unlisted_precision_grades_at_normal_load(self):
        for hardness, grade in (("hard", 4), ("hard", 9), ("soft", 4), ("soft", 9)):
            with self.subTest(hardness=hardness, grade=grade), self.assertRaises(ValueError):
                select_spur_gear_transverse_load_distribution_factor(
                    hardness, grade, 100.0
                )



if __name__ == "__main__":
    unittest.main()
