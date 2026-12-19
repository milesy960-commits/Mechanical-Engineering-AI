import unittest

from mechcalc.machine_elements.spur_gear_strength import (
    SpurGearFatigueChartDatum,
    build_spur_gear_mq_ml_midpoint_review_record,
    calculate_spur_gear_allowable_fatigue_stress_from_chart_data,
)


class SpurGearQualityMidpointReviewTests(unittest.TestCase):
    def datum(self, *, grade, value, **overrides):
        values = {
            "value": value,
            "figure_id": "图10-20",
            "material_key": "40Cr_quenched_tempered",
            "hardness_value": 280.0,
            "hardness_scale": "HBW",
            "quality_grade": grade,
            "source_id": "BK-MD11-1to4",
            "printed_page": 220,
            "pdf_page": 223,
            "verification_status": "approved_design_release",
            "approval_reference": "ENG-REVIEW-" + grade,
            "is_extrapolated": False,
            "value_uncertainty": 4.0,
            "chart_abscissa_value": 280.0,
            "chart_abscissa_quantity": "HBW",
            "material_condition_key": "tempered_qualified",
            "curve_id": f"{grade}_curve",
        }
        values.update(overrides)
        return SpurGearFatigueChartDatum(**values)

    def test_matching_approved_mq_ml_values_create_non_release_midpoint(self):
        mq = self.datum(grade="MQ", value=420.0)
        ml = self.datum(grade="ML", value=360.0)
        record = build_spur_gear_mq_ml_midpoint_review_record(
            mq, ml, engineering_rationale="Use textbook's usual MQ/ML midpoint practice."
        )
        self.assertEqual(record.midpoint_datum.value, 390.0)
        self.assertEqual(record.midpoint_datum.quality_grade, "MQ_ML_MIDPOINT")
        self.assertEqual(
            record.midpoint_datum.verification_status,
            "manual_review_required_quality_midpoint",
        )
        self.assertEqual(record.midpoint_datum.approval_reference, "")
        self.assertEqual(record.midpoint_datum.material_condition_key, "tempered_qualified")
        self.assertEqual(record.midpoint_datum.chart_abscissa_quantity, "HBW")
        self.assertEqual(record.midpoint_datum.chart_abscissa_value, 280.0)
        self.assertEqual(record.midpoint_datum.value_uncertainty, 4.0)
        self.assertEqual(record.midpoint_datum.curve_id, "derived_MQ_ML_midpoint")

    def test_midpoint_requires_approved_mq_and_ml_and_rationale(self):
        mq = self.datum(grade="MQ", value=420.0)
        ml = self.datum(grade="ML", value=360.0)
        with self.assertRaisesRegex(ValueError, "one MQ datum and one ML datum"):
            build_spur_gear_mq_ml_midpoint_review_record(
                self.datum(grade="ME", value=450.0), ml,
                engineering_rationale="test",
            )
        with self.assertRaisesRegex(ValueError, "MQ datum must be approved"):
            build_spur_gear_mq_ml_midpoint_review_record(
                self.datum(grade="MQ", value=420.0, verification_status="estimate_only"),
                ml, engineering_rationale="test",
            )
        with self.assertRaisesRegex(ValueError, "approval references"):
            build_spur_gear_mq_ml_midpoint_review_record(
                mq, self.datum(grade="ML", value=360.0, approval_reference=" "),
                engineering_rationale="test",
            )
        with self.assertRaisesRegex(ValueError, "engineering_rationale"):
            build_spur_gear_mq_ml_midpoint_review_record(mq, ml, engineering_rationale=" ")

    def test_midpoint_requires_complete_fatigue_limit_provenance(self):
        mq = self.datum(grade="MQ", value=420.0)
        ml = self.datum(grade="ML", value=360.0)
        with self.assertRaisesRegex(ValueError, "only to fatigue-limit figures"):
            build_spur_gear_mq_ml_midpoint_review_record(
                self.datum(grade="MQ", value=420.0, figure_id="图10-18"),
                self.datum(grade="ML", value=360.0, figure_id="图10-18"),
                engineering_rationale="test",
            )
        for override, message in (
            ({"material_condition_key": ""}, "material_condition_key"),
            ({"curve_id": ""}, "curve_id"),
            ({"chart_abscissa_value": None}, "chart_abscissa_value"),
            ({"chart_abscissa_quantity": ""}, "chart_abscissa_quantity"),
        ):
            with self.subTest(override=override):
                with self.assertRaisesRegex(ValueError, message):
                    build_spur_gear_mq_ml_midpoint_review_record(
                        mq, self.datum(grade="ML", value=360.0, **override),
                        engineering_rationale="test",
                    )

    def test_midpoint_rejects_material_hardness_source_and_extrapolation_mismatch(self):
        mq = self.datum(grade="MQ", value=420.0)
        mismatches = (
            {"material_key": "42CrMo"},
            {"hardness_value": 300.0},
            {"hardness_scale": "HRC"},
            {"source_id": "OTHER"},
            {"printed_page": 221},
            {"pdf_page": 224},
            {"material_condition_key": "carburized_not_tempered"},
            {"chart_abscissa_value": 300.0},
            {"chart_abscissa_quantity": "HRC"},
            {"is_extrapolated": True},
        )
        for override in mismatches:
            with self.subTest(override=override):
                ml = self.datum(grade="ML", value=360.0, **override)
                with self.assertRaises(ValueError):
                    build_spur_gear_mq_ml_midpoint_review_record(
                        mq, ml, engineering_rationale="test"
                    )

    def test_manual_midpoint_is_blocked_until_explicit_approval(self):
        mq = self.datum(grade="MQ", value=420.0)
        ml = self.datum(grade="ML", value=360.0)
        record = build_spur_gear_mq_ml_midpoint_review_record(
            mq, ml, engineering_rationale="review"
        )
        life = SpurGearFatigueChartDatum(
            value=0.92, figure_id="图10-18",
            material_key="40Cr_quenched_tempered", hardness_value=280.0,
            hardness_scale="HBW", quality_grade="MQ_ML_MIDPOINT",
            source_id="BK-MD11-1to4", printed_page=218, pdf_page=221,
            verification_status="approved_design_release",
            approval_reference="ENG-LIFE-001",
            material_condition_key="tempered_qualified",
            chart_abscissa_value=1_000_000.0,
            chart_abscissa_quantity="N_cycles",
            curve_id="life_MQ_ML_midpoint",
        )
        with self.assertRaisesRegex(ValueError, "not approved for design release"):
            calculate_spur_gear_allowable_fatigue_stress_from_chart_data(
                record.midpoint_datum, life, 1.5,
                stress_mode="bending", quality_grade="MQ_ML_MIDPOINT",
            )
        approved = SpurGearFatigueChartDatum(
            value=record.midpoint_datum.value, figure_id="图10-20",
            material_key=record.midpoint_datum.material_key,
            hardness_value=record.midpoint_datum.hardness_value,
            hardness_scale=record.midpoint_datum.hardness_scale,
            quality_grade="MQ_ML_MIDPOINT",
            source_id=record.midpoint_datum.source_id,
            printed_page=record.midpoint_datum.printed_page,
            pdf_page=record.midpoint_datum.pdf_page,
            verification_status="approved_design_release",
            approval_reference="ENG-MIDPOINT-001",
            material_condition_key=record.midpoint_datum.material_condition_key,
            chart_abscissa_value=record.midpoint_datum.chart_abscissa_value,
            chart_abscissa_quantity=record.midpoint_datum.chart_abscissa_quantity,
            curve_id=record.midpoint_datum.curve_id,
        )
        result = calculate_spur_gear_allowable_fatigue_stress_from_chart_data(
            approved, life, 1.5,
            stress_mode="bending", quality_grade="MQ_ML_MIDPOINT",
        )
        self.assertAlmostEqual(result.allowable_stress.allowable_stress_mpa, 390.0 * 0.92 / 1.5)


if __name__ == "__main__":
    unittest.main()
