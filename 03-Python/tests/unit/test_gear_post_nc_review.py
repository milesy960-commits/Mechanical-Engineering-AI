import unittest

from mechcalc.machine_elements.spur_gear_strength import (
    SpurGearFatigueChartDatum,
    build_spur_gear_post_nc_review_record,
    calculate_spur_gear_allowable_fatigue_stress_from_chart_data,
)


class SpurGearPostNcReviewTests(unittest.TestCase):
    def build_record(self, **overrides):
        values = {
            "life_factor_KN": 0.92,
            "cycles_N": 1.0e8,
            "cycles_Nc": 3.0e6,
            "figure_id": "图10-18",
            "material_group": 2,
            "material_key": "40Cr_quenched_tempered",
            "hardness_value": 280.0,
            "hardness_scale": "HBW",
            "quality_grade": "ME",
            "material_condition_key": "40Cr_quenched_tempered_core_qualified",
            "curve_id": "40Cr_quenched_tempered_group_2",
            "engineering_rationale": "Reviewer selected conservative value within the hatched empirical band.",
        }
        values.update(overrides)
        return build_spur_gear_post_nc_review_record(**values)

    def test_post_nc_selection_is_explicit_and_not_approved(self):
        record = self.build_record()
        self.assertEqual(record.cycles_N, 1.0e8)
        self.assertEqual(record.cycles_Nc, 3.0e6)
        self.assertEqual(record.material_group, 2)
        self.assertEqual(record.datum.figure_id, "图10-18")
        self.assertEqual(record.datum.printed_page, 218)
        self.assertEqual(record.datum.pdf_page, 221)
        self.assertEqual(
            record.datum.verification_status,
            "manual_review_required_post_Nc",
        )
        self.assertEqual(record.datum.approval_reference, "")

    def test_post_nc_empirical_selection_requires_cycles_above_nc(self):
        with self.assertRaisesRegex(ValueError, "cycles_N > cycles_Nc"):
            self.build_record(cycles_N=3.0e6)
        with self.assertRaisesRegex(ValueError, "cycles_N > cycles_Nc"):
            self.build_record(cycles_N=2.0e6)

    def test_post_nc_record_requires_valid_figure_group_and_rationale(self):
        with self.assertRaisesRegex(ValueError, "图10-18 or 图10-19"):
            self.build_record(figure_id="图10-20")
        with self.assertRaisesRegex(ValueError, "material_group"):
            self.build_record(material_group=5)
        with self.assertRaisesRegex(ValueError, "engineering_rationale"):
            self.build_record(engineering_rationale=" ")

    def test_post_nc_estimate_cannot_pass_eq_10_14_release_gate(self):
        record = self.build_record()
        fatigue_limit = SpurGearFatigueChartDatum(
            value=500.0,
            figure_id="图10-20",
            material_key="40Cr_quenched_tempered",
            hardness_value=280.0,
            hardness_scale="HBW",
            quality_grade="ME",
            source_id="BK-MD11-1to4",
            printed_page=220,
            pdf_page=223,
            verification_status="approved_design_release",
            approval_reference="ENG-REVIEW-001",
            material_condition_key="40Cr_quenched_tempered_core_qualified",
            curve_id="40Cr_ME_group_1",
            chart_abscissa_value=280.0,
            chart_abscissa_quantity="HBW",
        )
        with self.assertRaisesRegex(ValueError, "not approved for design release"):
            calculate_spur_gear_allowable_fatigue_stress_from_chart_data(
                fatigue_limit,
                record.datum,
                1.5,
                stress_mode="bending",
                quality_grade="ME",
            )


if __name__ == "__main__":
    unittest.main()
