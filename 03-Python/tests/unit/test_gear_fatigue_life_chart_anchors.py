"""Structural tests for manually read Chapter 10 fatigue-life chart anchors."""
import csv
import math
import unittest
from pathlib import Path

from mechcalc.core.chart_digitization import PiecewiseAxisCalibration


ROOT = next(
    parent for parent in Path(__file__).resolve().parents
    if (parent / "07-Mechanical-Knowledge").is_dir()
)
DATA = ROOT / "07-Mechanical-Knowledge" / "03-公式数据库"


def load(name):
    with (DATA / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


class GearFatigueLifeChartAnchorTests(unittest.TestCase):
    def test_figure_10_18_kfn_has_four_groups_and_source_pages(self):
        rows = load("齿轮图10-18_KFN曲线锚点估读.csv")
        self.assertEqual(len(rows), 8)
        self.assertEqual({row["curve_group"] for row in rows}, {"1", "2", "3", "4"})
        for group in ("1", "2", "3", "4"):
            curve = [row for row in rows if row["curve_group"] == group]
            self.assertEqual({row["anchor_type"] for row in curve}, {"N0", "Nc"})
            curve.sort(key=lambda row: float(row["N_cycles"]))
            self.assertLess(float(curve[0]["N_cycles"]), float(curve[1]["N_cycles"]))
            self.assertGreater(float(curve[0]["K_FN_estimate"]), float(curve[1]["K_FN_estimate"]))
        self.assertTrue(all(row["source_printed_page"] == "218" for row in rows))
        self.assertTrue(all(row["source_pdf_page"] == "221" for row in rows))
        self.assertTrue(all("not_design_release" in row["verification_status"] for row in rows))
        self.assertTrue(all(0 <= float(row["pixel_x_figure_crop"]) < 1020 for row in rows))
        self.assertTrue(all(0 <= float(row["pixel_y_figure_crop"]) < 540 for row in rows))

    def test_figure_10_19_khn_has_four_groups_and_source_pages(self):
        rows = load("齿轮图10-19_KHN曲线锚点估读.csv")
        self.assertEqual(len(rows), 8)
        self.assertEqual({row["curve_group"] for row in rows}, {"1", "2", "3", "4"})
        for group in ("1", "2", "3", "4"):
            curve = [row for row in rows if row["curve_group"] == group]
            self.assertEqual({row["anchor_type"] for row in curve}, {"N0", "Nc"})
            curve.sort(key=lambda row: float(row["N_cycles"]))
            self.assertLess(float(curve[0]["N_cycles"]), float(curve[1]["N_cycles"]))
            self.assertGreater(float(curve[0]["K_HN_estimate"]), float(curve[1]["K_HN_estimate"]))
        self.assertTrue(all(row["source_printed_page"] == "219" for row in rows))
        self.assertTrue(all(row["source_pdf_page"] == "222" for row in rows))
        self.assertTrue(all("not_design_release" in row["verification_status"] for row in rows))
        self.assertTrue(all(0 <= float(row["pixel_x_figure_crop"]) < 890 for row in rows))
        self.assertTrue(all(0 <= float(row["pixel_y_figure_crop"]) < 610 for row in rows))


    def test_fatigue_limit_figure_panel_maps_cover_all_five_panels(self):
        expected = {
            "齿轮图10-20_材料系列与坐标映射.csv": ("图10-20", "σ_Flim_MPa", "219,220", "222,223"),
            "齿轮图10-21_材料系列与坐标映射.csv": ("图10-21", "σ_Hlim_MPa", "221,222", "224,225"),
        }
        for filename, (figure, stress_axis, printed_pages, pdf_pages) in expected.items():
            rows = load(filename)
            with self.subTest(filename=filename):
                self.assertEqual(len(rows), 5)
                self.assertEqual({row["figure_id"] for row in rows}, {figure})
                self.assertEqual({row["panel"] for row in rows}, {"a", "b", "c", "d", "e"})
                self.assertTrue(all(row["stress_axis"] == stress_axis for row in rows))
                self.assertTrue(all(row["hardness_axis"] in {"HBW", "HRC|HV"} for row in rows))
                self.assertTrue(all(row["quality_grade_labels"] == "ME|MQ|ML" for row in rows))
                for row in rows:
                    expected_status = {
                        ("图10-20", "a"): "partial_hough_trace_5_visible_curves_legend_crosswalk_reviewed_not_design_release",
                        ("图10-20", "b"): "source_raster_hough_trace_28_points_overlay_reviewed_not_design_release",
                        ("图10-20", "c"): "partial_hough_trace_10_branches_57_points_material_crosswalk_pending_partial_source_image_crosswalk_5_right_2_left_branches_3_left_solid_unresolved_not_design_release",
                        ("图10-20", "d"): "source_image_centerline_trace_51_points_six_branches_dual_axis_estimate_only_not_design_release",
                        ("图10-20", "e"): "source_image_centerline_trace_69_points_eight_branches_dual_axis_estimate_only_not_design_release",
                        ("图10-21", "a"): "six_branch_source_ink_candidates_not_design_release",
                        ("图10-21", "b"): "source_image_centerline_trace_600dpi_28_points_crosschecked_not_design_release",
                        ("图10-21", "c"): "partial_hough_trace_5_right_hand_branches_34_points_plus_5_left_fragments_27_points_material_crosswalk_pending_partial_source_image_crosswalk_5_right_3_left_2_left_solid_unresolved_not_design_release",
                        ("图10-21", "d"): "six_branch_trace_27_points_carb_3_each_surface_6_each_grid_overlap_not_design_release",
                        ("图10-21", "e"): "source_image_centerline_trace_75_points_six_branches_dual_axis_estimate_only_not_design_release",
                    }[(figure, row["panel"])]
                    self.assertEqual(row["verification_status"], expected_status)
                self.assertEqual(
                    {row["source_printed_pages"] for row in rows},
                    set(printed_pages.split(",")),
                )
                self.assertEqual(
                    {row["source_pdf_pages"] for row in rows},
                    set(pdf_pages.split(",")),
                )


    def test_life_chart_endpoint_estimates_match_multi_tick_axis_calibration(self):
        figures = (
            (
                "图10-18",
                "齿轮图10-18_坐标轴刻度锚点.csv",
                "齿轮图10-18_KFN曲线锚点估读.csv",
            ),
            (
                "图10-19",
                "齿轮图10-19_坐标轴刻度锚点.csv",
                "齿轮图10-19_KHN曲线锚点估读.csv",
            ),
        )
        for figure, calibration_file, endpoint_file in figures:
            calibration_rows = load(calibration_file)
            endpoint_rows = load(endpoint_file)
            x_rows = sorted(
                (row for row in calibration_rows if row["axis_name"] == "x"),
                key=lambda row: float(row["pixel_coordinate"]),
            )
            y_rows = sorted(
                (row for row in calibration_rows if row["axis_name"] == "y"),
                key=lambda row: float(row["pixel_coordinate"]),
            )
            x_axis = PiecewiseAxisCalibration(
                tuple((float(row["pixel_coordinate"]), float(row["axis_value"])) for row in x_rows),
                scale="log10",
            )
            y_axis = PiecewiseAxisCalibration(
                tuple((float(row["pixel_coordinate"]), float(row["axis_value"])) for row in y_rows),
                scale="linear",
            )
            for row in endpoint_rows:
                self.assertEqual(row["figure_id"], figure)
                n_from_pixel = x_axis.pixel_to_value(float(row["pixel_x_figure_crop"]))
                k_from_pixel = y_axis.pixel_to_value(float(row["pixel_y_figure_crop"]))
                n_declared = float(row["N_cycles"])
                k_declared = float(
                    row["K_FN_estimate"] if figure == "图10-18" else row["K_HN_estimate"]
                )
                with self.subTest(figure=figure, group=row["curve_group"], endpoint=row["anchor_type"]):
                    self.assertLess(abs(math.log10(n_from_pixel / n_declared)), 0.08)
                    self.assertLess(abs(k_from_pixel - k_declared), 0.03)


    def test_provisional_kfn_khn_segment_samples_are_monotonic_and_bounded(self):
        datasets = (
            ("齿轮图10-18_KFN曲线分段采样估读.csv", "K_FN_estimate", "218", "221"),
            ("齿轮图10-19_KHN曲线分段采样估读.csv", "K_HN_estimate", "219", "222"),
        )
        for filename, factor_column, printed_page, pdf_page in datasets:
            rows = load(filename)
            with self.subTest(filename=filename):
                self.assertEqual(len(rows), 28)
                self.assertEqual({row["curve_group"] for row in rows}, {"1", "2", "3", "4"})
                self.assertTrue(all(row["source_printed_page"] == printed_page for row in rows))
                self.assertTrue(all(row["source_pdf_page"] == pdf_page for row in rows))
                self.assertTrue(all(row["verification_status"] == "superseded_wrong_group_or_endpoint_not_design_release" for row in rows))
                self.assertTrue(all(float(row["N_uncertainty"]) > 0 for row in rows))
                self.assertTrue(all(float(row[factor_column.replace("_estimate", "") + "_uncertainty"]) > 0 for row in rows))
                self.assertEqual({row["pixel_half_width_assumption"] for row in rows}, {"1.5"})
                for group in ("1", "2", "3", "4"):
                    curve = sorted(
                        (row for row in rows if row["curve_group"] == group),
                        key=lambda row: int(row["sample_index"]),
                    )
                    cycles = [float(row["N_cycles"]) for row in curve]
                    factors = [float(row[factor_column]) for row in curve]
                    self.assertEqual(len(curve), 7)
                    self.assertTrue(all(a < b for a, b in zip(cycles, cycles[1:])))
                    self.assertTrue(all(a > b for a, b in zip(factors, factors[1:])))


    def test_figure_10_20_panel_b_segment_data_matches_axis_calibration(self):
        calibration = load("齿轮图10-20_b_坐标轴刻度锚点.csv")
        rows = load("齿轮图10-20_b_正火低碳钢铸钢_σFlim估读.csv")
        x_rows = sorted(
            (row for row in calibration if row["axis_name"] == "x"),
            key=lambda row: float(row["pixel_coordinate"]),
        )
        y_rows = sorted(
            (row for row in calibration if row["axis_name"] == "y"),
            key=lambda row: float(row["pixel_coordinate"]),
        )
        x_axis = PiecewiseAxisCalibration(
            tuple((float(row["pixel_coordinate"]), float(row["axis_value"])) for row in x_rows)
        )
        y_axis = PiecewiseAxisCalibration(
            tuple((float(row["pixel_coordinate"]), float(row["axis_value"])) for row in y_rows)
        )
        self.assertEqual(len(rows), 28)
        self.assertEqual(
            {row["curve_id"] for row in rows},
            {
                "normalizing_low_carbon_steel_ME",
                "cast_steel_ME",
                "normalizing_low_carbon_steel_ML_MQ",
                "cast_steel_ML_MQ",
            },
        )
        self.assertTrue(all(row["source_printed_page"] == "219" for row in rows))
        self.assertTrue(all(row["source_pdf_page"] == "222" for row in rows))
        self.assertTrue(all(row["verification_status"] == "interpolated_from_manual_endpoints_not_design_release" for row in rows))
        for row in rows:
            with self.subTest(curve=row["curve_id"], sample=row["sample_index"]):
                hb = x_axis.pixel_to_value(float(row["pixel_x_figure_crop"]))
                stress = y_axis.pixel_to_value(float(row["pixel_y_figure_crop"]))
                self.assertAlmostEqual(hb, float(row["hardness_HBW"]), delta=0.01)
                self.assertAlmostEqual(stress, float(row["sigma_Flim_MPa"]), delta=0.01)
                self.assertGreater(float(row["hardness_uncertainty_HBW"]), 0)
                self.assertGreater(float(row["stress_uncertainty_MPa"]), 0)


    def test_figure_10_21_panel_b_segment_data_matches_axis_calibration(self):
        calibration = load("齿轮图10-21_b_坐标轴刻度锚点.csv")
        rows = load("齿轮图10-21_b_正火处理钢铸钢_σHlim估读.csv")
        x_rows = sorted(
            (row for row in calibration if row["axis_name"] == "x"),
            key=lambda row: float(row["pixel_coordinate"]),
        )
        y_rows = sorted(
            (row for row in calibration if row["axis_name"] == "y"),
            key=lambda row: float(row["pixel_coordinate"]),
        )
        x_axis = PiecewiseAxisCalibration(
            tuple((float(row["pixel_coordinate"]), float(row["axis_value"])) for row in x_rows)
        )
        y_axis = PiecewiseAxisCalibration(
            tuple((float(row["pixel_coordinate"]), float(row["axis_value"])) for row in y_rows)
        )
        self.assertEqual(len(rows), 28)
        self.assertEqual(
            {row["curve_id"] for row in rows},
            {
                "normalizing_steel_ME",
                "cast_steel_ME",
                "normalizing_steel_ML_MQ",
                "cast_steel_ML_MQ",
            },
        )
        self.assertTrue(all(row["source_printed_page"] == "221" for row in rows))
        self.assertTrue(all(row["source_pdf_page"] == "224" for row in rows))
        self.assertTrue(all(row["verification_status"] == "interpolated_from_manual_endpoints_not_design_release" for row in rows))
        for row in rows:
            with self.subTest(curve=row["curve_id"], sample=row["sample_index"]):
                hb = x_axis.pixel_to_value(float(row["pixel_x_page_3x"]))
                stress = y_axis.pixel_to_value(float(row["pixel_y_page_3x"]))
                self.assertAlmostEqual(hb, float(row["hardness_HBW"]), delta=0.01)
                self.assertAlmostEqual(stress, float(row["sigma_Hlim_MPa"]), delta=0.01)
                self.assertGreater(float(row["hardness_uncertainty_HBW"]), 0)
                self.assertGreater(float(row["stress_uncertainty_MPa"]), 0)


if __name__ == "__main__":
    unittest.main()
