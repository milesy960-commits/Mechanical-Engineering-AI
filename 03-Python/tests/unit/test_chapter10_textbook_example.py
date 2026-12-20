"""Regression benchmark for 濮良贵《机械设计》第十一版例题10-1.

Source: printed pp.222-226, PDF pp.225-229. Chart factors are the
values explicitly read and used by the printed worked example; this test
checks arithmetic/engineering-equation integration, not independent chart
accuracy. Printed p.218 specifies SF>=1.5 for straight bevel gears, not
spur gears. The more conservative project guard is intentionally retained.
"""
import csv
import unittest
from pathlib import Path

from mechcalc.machine_elements.spur_gear_strength import (
    calculate_spur_gear_allowable_fatigue_stress,
    calculate_spur_gear_bending_stress,
    calculate_spur_gear_contact_stress,
    calculate_spur_gear_stress_cycles,
    calculate_spur_gear_zone_factor,
    design_spur_gear_module_from_bending,
)


class Chapter10TextbookExample10_1Tests(unittest.TestCase):
    def test_life_cycles_and_allowable_stresses(self):
        life_hours = 15 * 250 * 2 * 8  # two shifts/day, 8 h/shift
        pinion_cycles = calculate_spur_gear_stress_cycles(970.0, 1.0, life_hours)
        actual_ratio = 77.0 / 24.0  # selected integer tooth counts in Example 10-1
        gear_cycles = calculate_spur_gear_stress_cycles(970.0 / actual_ratio, 1.0, life_hours)
        self.assertAlmostEqual(pinion_cycles, 3.492e9, delta=1.0)
        self.assertAlmostEqual(gear_cycles, 1.0884155844e9, delta=1.0)

        # Printed Example 10-1 uses SF=1.4, within the general textbook range.
        # The project independently retains its conservative SF>=1.5 policy. Preserve the example arithmetic
        # explicitly while ensuring the production API rejects that value.
        with self.assertRaisesRegex(ValueError, "must be >= 1.5"):
            calculate_spur_gear_allowable_fatigue_stress(
                500.0, 0.85, 1.4, stress_mode="bending"
            )
        with self.assertRaisesRegex(ValueError, "must be >= 1.5"):
            calculate_spur_gear_allowable_fatigue_stress(
                320.0, 0.88, 1.4, stress_mode="bending"
            )
        bending_1_example = 0.85 * 500.0 / 1.4
        bending_2_example = 0.88 * 320.0 / 1.4
        bending_1_rule = calculate_spur_gear_allowable_fatigue_stress(
            500.0, 0.85, 1.5, stress_mode="bending"
        )
        bending_2_rule = calculate_spur_gear_allowable_fatigue_stress(
            320.0, 0.88, 1.5, stress_mode="bending"
        )
        contact_1 = calculate_spur_gear_allowable_fatigue_stress(
            600.0, 0.88, 1.0, stress_mode="contact"
        )
        contact_2 = calculate_spur_gear_allowable_fatigue_stress(
            550.0, 0.91, 1.0, stress_mode="contact"
        )
        self.assertAlmostEqual(bending_1_example, 303.5714286, places=6)
        self.assertAlmostEqual(bending_2_example, 201.1428571, places=6)
        self.assertAlmostEqual(bending_1_rule.allowable_stress_mpa, 283.3333333, places=6)
        self.assertAlmostEqual(bending_2_rule.allowable_stress_mpa, 187.7333333, places=6)
        self.assertAlmostEqual(contact_1.allowable_stress_mpa, 528.0, places=8)
        self.assertAlmostEqual(contact_2.allowable_stress_mpa, 500.5, places=8)

    def test_initial_bending_module_and_final_stresses(self):
        module_trial = design_spur_gear_module_from_bending(
            torque_nmm=1.083e5,
            pinion_tooth_count=24,
            face_width_coefficient_phi_d=1.0,
            bending_load_factor_KF=1.3,
            tooth_form_factor_YFa=2.226,
            stress_correction_factor_YSa=1.764,
            bending_contact_ratio_factor_Yepsilon=0.688,
            allowable_bending_stress_mpa=201.0,
        )
        self.assertAlmostEqual(module_trial, 1.872, delta=0.002)

        torque = 1.083e5
        d1 = 70.0
        ft = 2.0 * torque / d1
        kf = 1.0 * 1.087 * 1.0 * 1.276
        kh = 1.0 * 1.087 * 1.0 * 1.316
        sigma_f1 = calculate_spur_gear_bending_stress(
            torque, 2.0, 35, 75.0, kf, 2.65, 1.58, 0.688
        )
        sigma_f2 = calculate_spur_gear_bending_stress(
            torque, 2.0, 35, 70.0, kf, 2.226, 1.764, 0.688
        )
        sigma_h = calculate_spur_gear_contact_stress(
            torque, d1, 3.2, 70.0, kh,
            calculate_spur_gear_zone_factor(20.0), 189.8, 0.873
        )
        self.assertAlmostEqual(ft, 3094.2857143, places=5)
        self.assertAlmostEqual(kf, 1.387012, places=8)
        self.assertAlmostEqual(kh, 1.430492, places=8)
        self.assertAlmostEqual(sigma_f1, 82.42155, delta=0.02)
        self.assertAlmostEqual(sigma_f2, 82.81801, delta=0.02)
        self.assertAlmostEqual(sigma_h, 450.07122, delta=0.03)
        self.assertLess(sigma_f1, 303.5714286)
        self.assertLess(sigma_f2, 201.1428571)
        self.assertLess(sigma_h, 500.5)


    def test_example_10_1_cycles_are_in_the_post_nc_empirical_regions(self):
        # Example 10-1 selects KFN/KHN from the hatched N>Nc regions.
        # Compare against current v3 source-trace endpoints; v2 endpoints are
        # retained only as historical evidence and are not the current Nc basis.
        # Those values are experience-based selections, not curve extrapolations.
        life_hours = 15 * 250 * 2 * 8
        pinion_cycles = calculate_spur_gear_stress_cycles(970.0, 1.0, life_hours)
        actual_ratio = 77.0 / 24.0
        gear_cycles = calculate_spur_gear_stress_cycles(
            970.0 / actual_ratio, 1.0, life_hours
        )
        root = Path(__file__).resolve().parents[3]
        endpoint_path = (
            root / "07-Mechanical-Knowledge" / "03-公式数据库"
            / "齿轮图10-18_10-19原图组号端点复核_v3.csv"
        )
        with endpoint_path.open(encoding="utf-8-sig", newline="") as stream:
            endpoints = list(csv.DictReader(stream))
        for figure in ("图10-18", "图10-19"):
            nc_values = [
                float(row["N_cycles_estimate"])
                for row in endpoints
                if row["figure_id"] == figure and row["anchor_type"] == "Nc"
            ]
            self.assertEqual(len(nc_values), 4)
            self.assertGreater(pinion_cycles, max(nc_values), figure)
            self.assertGreater(gear_cycles, max(nc_values), figure)


    def test_example_10_1_fatigue_material_and_life_factor_source_crosswalk(self):
        root = Path(__file__).resolve().parents[3]
        data_path = (
            root / "07-Mechanical-Knowledge" / "03-公式数据库"
            / "例题10-1疲劳极限与寿命系数材料组来源闭环.csv"
        )
        with data_path.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual([row["gear_member"] for row in rows], ["pinion", "gear"])
        expected = {
            "pinion": {
                "material": "40Cr", "hardness": 280,
                "sigma_F_lim_mpa": 500, "K_FN": 0.85,
                "sigma_H_lim_mpa": 600, "K_HN": 0.88,
                "stress_cycles": 3.492e9,
            },
            "gear": {
                "material": "45钢", "hardness": 240,
                "sigma_F_lim_mpa": 320, "K_FN": 0.88,
                "sigma_H_lim_mpa": 550, "K_HN": 0.91,
                "stress_cycles": 1.088e9,
            },
        }
        for row in rows:
            values = expected[row["gear_member"]]
            self.assertEqual(row["material"], values["material"])
            self.assertEqual(row["heat_treatment"], "调质")
            self.assertEqual(int(row["hardness"]), values["hardness"])
            for field in ("sigma_F_lim_mpa", "K_FN", "sigma_H_lim_mpa", "K_HN", "stress_cycles"):
                self.assertAlmostEqual(float(row[field]), values[field], delta=1.0e-8)
            self.assertEqual(row["figure_K_FN_group"], "1")
            self.assertEqual(row["figure_K_HN_group"], "1")
            self.assertEqual(row["figure_K_FN"], "图10-18")
            self.assertEqual(row["figure_K_HN"], "图10-19")
            self.assertEqual(row["figure_sigma_F_lim"], "图10-20(c)")
            self.assertEqual(row["figure_sigma_H_lim"], "图10-21(c)")
            self.assertEqual(row["quality_branch_status"], "not_explicitly_identified_in_example")
            self.assertEqual(row["verification_status"], "source_example_benchmark_only")
            self.assertIn("调质钢", row["applicability_note"])
            self.assertIn("不可由主曲线外插", row["applicability_note"])
        self.assertEqual(
            {(row["figure_sigma_F_printed_page"], row["figure_sigma_F_pdf_page"]) for row in rows},
            {("220", "223")},
        )
        self.assertEqual(
            {(row["figure_sigma_H_printed_page"], row["figure_sigma_H_pdf_page"]) for row in rows},
            {("221", "224")},
        )
        self.assertEqual(
            {(row["example_value_page_printed"], row["example_value_page_pdf"]) for row in rows},
            {("225", "228")},
        )

if __name__ == "__main__":
    unittest.main()
