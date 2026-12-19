import csv
import unittest
from dataclasses import replace
from pathlib import Path

from mechcalc.core.chart_digitization import MonotoneCurveTrace
from mechcalc.machine_elements.spur_gear_strength import (
    SpurGearFatigueChartDatum,
    build_spur_gear_fatigue_chart_datum_from_trace,
    calculate_spur_gear_allowable_fatigue_stress_from_chart_data,
)


class SpurGearChartTraceBridgeTests(unittest.TestCase):
    def setUp(self):
        self.trace = MonotoneCurveTrace(
            x_values=(100.0, 200.0, 300.0),
            y_values=(400.0, 500.0, 550.0),
            y_uncertainties=(4.0, 6.0, 8.0),
        )

    def build_limit(self, x=200.0):
        return build_spur_gear_fatigue_chart_datum_from_trace(
            self.trace,
            chart_abscissa_value=x,
            chart_abscissa_quantity="HBW",
            figure_id="图10-20",
            material_key="normalizing_low_carbon_steel",
            hardness_value=200.0,
            hardness_scale="HBW",
            quality_grade="ME",
            source_id="BK-MD11-1to4",
            printed_page=219,
            pdf_page=222,
            material_condition_key="normalizing_steel_core_hardness_qualified",
            curve_id="panel_a_ME_curve",
        )

    def test_trace_interpolation_preserves_value_uncertainty_and_provenance(self):
        datum = self.build_limit()
        self.assertEqual(datum.value, 500.0)
        self.assertEqual(datum.value_uncertainty, 6.0)
        self.assertEqual(datum.chart_abscissa_value, 200.0)
        self.assertEqual(datum.chart_abscissa_quantity, "HBW")
        self.assertEqual(datum.verification_status, "estimate_only")
        self.assertEqual(datum.approval_reference, "")
        self.assertEqual(datum.figure_id, "图10-20")

    def test_trace_bridge_refuses_extrapolation(self):
        with self.assertRaisesRegex(ValueError, "extrapolation is disabled"):
            self.build_limit(350.0)

    def test_estimate_datum_is_blocked_until_explicit_engineering_approval(self):
        estimate = self.build_limit()
        life = SpurGearFatigueChartDatum(
            value=0.95,
            figure_id="图10-18",
            material_key="normalizing_low_carbon_steel",
            hardness_value=200.0,
            hardness_scale="HBW",
            quality_grade="ME",
            source_id="BK-MD11-1to4",
            printed_page=218,
            pdf_page=221,
            verification_status="approved_design_release",
            approval_reference="ENG-LIFE-REVIEW-001",
            material_condition_key="normalizing_steel_core_hardness_qualified",
            chart_abscissa_value=1_000_000.0,
            chart_abscissa_quantity="N_cycles",
            curve_id="normalizing_steel_ME",
        )
        with self.assertRaisesRegex(ValueError, "not approved for design release"):
            calculate_spur_gear_allowable_fatigue_stress_from_chart_data(
                estimate, life, 1.5,
                stress_mode="bending", quality_grade="ME",
            )
        approved = replace(
            estimate,
            verification_status="approved_design_release",
            approval_reference="ENG-FLIM-REVIEW-001",
        )
        result = calculate_spur_gear_allowable_fatigue_stress_from_chart_data(
            approved, life, 1.5,
            stress_mode="bending", quality_grade="ME",
        )
        self.assertAlmostEqual(
            result.allowable_stress.allowable_stress_mpa,
            500.0 * 0.95 / 1.5,
        )
        self.assertEqual(result.fatigue_limit_datum.value_uncertainty, 6.0)

    def test_fatigue_limit_and_life_factor_must_match_heat_treatment_condition(self):
        estimate = self.build_limit()
        approved_limit = replace(
            estimate,
            verification_status="approved_design_release",
            approval_reference="ENG-FLIM-REVIEW-002",
        )
        mismatched_life = SpurGearFatigueChartDatum(
            value=0.95,
            figure_id="图10-18",
            material_key="normalizing_low_carbon_steel",
            hardness_value=200.0,
            hardness_scale="HBW",
            quality_grade="ME",
            source_id="BK-MD11-1to4",
            printed_page=218,
            pdf_page=221,
            verification_status="approved_design_release",
            approval_reference="ENG-LIFE-REVIEW-002",
            material_condition_key="cast_steel_different_heat_treatment",
            chart_abscissa_value=1_000_000.0,
            chart_abscissa_quantity="N_cycles",
            curve_id="cast_steel_ME",
        )
        with self.assertRaisesRegex(ValueError, "material_condition_key"):
            calculate_spur_gear_allowable_fatigue_stress_from_chart_data(
                approved_limit, mismatched_life, 1.5,
                stress_mode="bending", quality_grade="ME",
            )

    def test_source_csv_to_trace_to_calculation_datum_pipeline(self):
        root = Path(__file__).resolve().parents[3]
        csv_path = (
            root / "07-Mechanical-Knowledge" / "03-公式数据库"
            / "齿轮图10-21_b_正火处理钢铸钢_Hough源图复核_v2.csv"
        )
        with csv_path.open(encoding="utf-8-sig", newline="") as stream:
            rows = [
                row for row in csv.DictReader(stream)
                if row["curve_id"] == "normalizing_steel_ME"
            ]
        trace = MonotoneCurveTrace.from_mappings(
            rows,
            x_field="hardness_HBW",
            y_field="sigma_Hlim_MPa",
            uncertainty_field="stress_uncertainty_MPa",
        )
        datum = build_spur_gear_fatigue_chart_datum_from_trace(
            trace,
            chart_abscissa_value=150.0,
            chart_abscissa_quantity="HBW",
            figure_id="图10-21",
            material_key="normalizing_low_carbon_steel",
            hardness_value=150.0,
            hardness_scale="HBW",
            quality_grade="ME",
            source_id="BK-MD11-1to4",
            printed_page=221,
            pdf_page=224,
            material_condition_key="normalizing_steel_core_hardness_qualified",
            curve_id="normalizing_steel_ME",
        )
        self.assertGreater(datum.value, 0)
        self.assertGreater(datum.value_uncertainty, 0)
        self.assertEqual(datum.chart_abscissa_quantity, "HBW")
        self.assertEqual(datum.verification_status, "estimate_only")
        self.assertEqual(datum.approval_reference, "")
        self.assertEqual(datum.curve_id, "normalizing_steel_ME")

    def test_required_chart_metadata_and_trace_type_are_enforced(self):
        with self.assertRaisesRegex(TypeError, "MonotoneCurveTrace"):
            build_spur_gear_fatigue_chart_datum_from_trace(
                object(), chart_abscissa_value=200.0,
                chart_abscissa_quantity="HBW", figure_id="图10-20",
                material_key="steel", hardness_value=280.0,
                hardness_scale="HBW", quality_grade="ME",
                source_id="BK-MD11-1to4", printed_page=219, pdf_page=222,
            )
        with self.assertRaisesRegex(ValueError, "chart_abscissa_quantity"):
            build_spur_gear_fatigue_chart_datum_from_trace(
                self.trace, chart_abscissa_value=200.0,
                chart_abscissa_quantity=" ", figure_id="图10-20",
                material_key="steel", hardness_value=280.0,
                hardness_scale="HBW", quality_grade="ME",
                source_id="BK-MD11-1to4", printed_page=219, pdf_page=222,
            )


if __name__ == "__main__":
    unittest.main()
