import unittest
from dataclasses import replace

from mechcalc.machine_elements.spur_gear_strength import (
    SpurGearFatigueChartDatum,
    calculate_spur_gear_allowable_fatigue_stress_from_chart_data,
)


def datum(
    value,
    figure_id,
    *,
    material_key="40Cr_qt",
    hardness_value=280.0,
    hardness_scale="HBW",
    quality_grade="MQ",
    status="approved_design_release",
    extrapolated=False,
):
    return SpurGearFatigueChartDatum(
        value=value,
        figure_id=figure_id,
        material_key=material_key,
        hardness_value=hardness_value,
        hardness_scale=hardness_scale,
        quality_grade=quality_grade,
        source_id="BK-MD11-1to4",
        printed_page={"图10-18": 218, "图10-19": 219, "图10-20": 220, "图10-21": 221}[figure_id],
        pdf_page={"图10-18": 221, "图10-19": 222, "图10-20": 223, "图10-21": 224}[figure_id],
        verification_status=status,
        approval_reference="DATA-REVIEW-APPROVAL-001" if status == "approved_design_release" else "",
        is_extrapolated=extrapolated,
        material_condition_key="40Cr_qt_core_hardness_qualified",
        curve_id=f"{figure_id}_{quality_grade}_group1",
        chart_abscissa_value=hardness_value if figure_id in ("图10-20", "图10-21") else 1_000_000.0,
        chart_abscissa_quantity=hardness_scale if figure_id in ("图10-20", "图10-21") else "N_cycles",
    )


class SpurGearFatigueChartReleaseGateTests(unittest.TestCase):
    def test_bending_requires_figures_10_20_and_10_18_and_preserves_provenance(self):
        limit = datum(500.0, "图10-20")
        life = datum(0.9, "图10-18")
        selection = calculate_spur_gear_allowable_fatigue_stress_from_chart_data(
            limit, life, 1.5, stress_mode="bending", quality_grade="MQ"
        )
        self.assertAlmostEqual(selection.allowable_stress.allowable_stress_mpa, 300.0)
        self.assertIs(selection.fatigue_limit_datum, limit)
        self.assertIs(selection.life_factor_datum, life)

    def test_contact_requires_figures_10_21_and_10_19(self):
        limit = datum(600.0, "图10-21")
        life = datum(0.95, "图10-19")
        selection = calculate_spur_gear_allowable_fatigue_stress_from_chart_data(
            limit, life, 1.0, stress_mode="contact", quality_grade="MQ"
        )
        self.assertAlmostEqual(selection.allowable_stress.allowable_stress_mpa, 570.0)

    def test_estimate_only_chart_data_is_rejected(self):
        limit = datum(500.0, "图10-20")
        life = datum(0.9, "图10-18", status="interpolated_from_manual_endpoints_not_design_release")
        with self.assertRaisesRegex(ValueError, "not approved for design release"):
            calculate_spur_gear_allowable_fatigue_stress_from_chart_data(
                limit, life, 1.5, stress_mode="bending", quality_grade="MQ"
            )

    def test_wrong_figure_pair_is_rejected(self):
        limit = datum(500.0, "图10-21")
        life = datum(0.9, "图10-18")
        with self.assertRaisesRegex(ValueError, "图10-20 is required"):
            calculate_spur_gear_allowable_fatigue_stress_from_chart_data(
                limit, life, 1.5, stress_mode="bending", quality_grade="MQ"
            )

    def test_material_hardness_and_grade_must_match(self):
        limit = datum(500.0, "图10-20")
        life = datum(0.9, "图10-18", material_key="45steel_qt")
        with self.assertRaisesRegex(ValueError, "material_key values must match"):
            calculate_spur_gear_allowable_fatigue_stress_from_chart_data(
                limit, life, 1.5, stress_mode="bending", quality_grade="MQ"
            )

        life = datum(0.9, "图10-18", hardness_value=260.0)
        with self.assertRaisesRegex(ValueError, "hardness values must match"):
            calculate_spur_gear_allowable_fatigue_stress_from_chart_data(
                limit, life, 1.5, stress_mode="bending", quality_grade="MQ"
            )

        life = datum(0.9, "图10-18", quality_grade="ME")
        with self.assertRaisesRegex(ValueError, "does not cover requested quality_grade"):
            calculate_spur_gear_allowable_fatigue_stress_from_chart_data(
                limit, life, 1.5, stress_mode="bending", quality_grade="MQ"
            )

    def test_extrapolated_chart_data_requires_explicit_opt_in(self):
        limit = datum(500.0, "图10-20", extrapolated=True)
        life = datum(0.9, "图10-18")
        with self.assertRaisesRegex(ValueError, "explicit allow_extrapolation"):
            calculate_spur_gear_allowable_fatigue_stress_from_chart_data(
                limit, life, 1.5, stress_mode="bending", quality_grade="MQ"
            )
        result = calculate_spur_gear_allowable_fatigue_stress_from_chart_data(
            limit, life, 1.5, stress_mode="bending", quality_grade="MQ", allow_extrapolation=True
        )
        self.assertAlmostEqual(result.allowable_stress.allowable_stress_mpa, 300.0)


    def test_release_gate_requires_condition_curve_and_axis_provenance(self):
        limit = datum(500.0, "图10-20")
        life = datum(0.9, "图10-18")
        with self.assertRaisesRegex(ValueError, "material_condition_key is required"):
            calculate_spur_gear_allowable_fatigue_stress_from_chart_data(
                replace(limit, material_condition_key=""), life, 1.5,
                stress_mode="bending", quality_grade="MQ",
            )
        with self.assertRaisesRegex(ValueError, "curve_id is required"):
            calculate_spur_gear_allowable_fatigue_stress_from_chart_data(
                replace(limit, curve_id=""), life, 1.5,
                stress_mode="bending", quality_grade="MQ",
            )
        with self.assertRaisesRegex(ValueError, "fatigue-limit chart abscissa value"):
            calculate_spur_gear_allowable_fatigue_stress_from_chart_data(
                replace(limit, chart_abscissa_value=250.0), life, 1.5,
                stress_mode="bending", quality_grade="MQ",
            )
        with self.assertRaisesRegex(ValueError, "fatigue-life chart abscissa quantity"):
            calculate_spur_gear_allowable_fatigue_stress_from_chart_data(
                limit, replace(life, chart_abscissa_quantity="HBW"), 1.5,
                stress_mode="bending", quality_grade="MQ",
            )

    def test_shared_ml_equals_mq_curve_supports_explicit_ml_or_mq_request(self):
        limit = datum(500.0, "图10-20", quality_grade="ML=MQ")
        life = datum(0.9, "图10-18", quality_grade="ML=MQ")
        ml = calculate_spur_gear_allowable_fatigue_stress_from_chart_data(
            limit, life, 1.5, stress_mode="bending", quality_grade="ML"
        )
        mq = calculate_spur_gear_allowable_fatigue_stress_from_chart_data(
            limit, life, 1.5, stress_mode="bending", quality_grade="MQ"
        )
        self.assertEqual(
            ml.allowable_stress.allowable_stress_mpa,
            mq.allowable_stress.allowable_stress_mpa,
        )


if __name__ == "__main__":
    unittest.main()
