import csv
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "07-Mechanical-Knowledge" / "03-公式数据库"


class Chapter10FatiguePanelConditionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with (DATA / "第10章图10-20_10-21材料面板适用条件复核.csv").open(
            encoding="utf-8-sig", newline=""
        ) as stream:
            cls.rows = list(csv.DictReader(stream))
        with (DATA / "第10章图10-20_10-21面板材料条件与数据状态注册表.csv").open(
            encoding="utf-8-sig", newline=""
        ) as stream:
            cls.registry = list(csv.DictReader(stream))

    def test_all_ten_material_panels_are_present_once(self):
        keys = [(row["figure_id"], row["panel"]) for row in self.rows]
        self.assertEqual(len(keys), 10)
        self.assertEqual(len(set(keys)), 10)
        self.assertEqual(
            set(keys),
            {(f"图10-{figure}", panel) for figure in (20, 21) for panel in "abcde"},
        )

    def test_source_pages_and_axes_are_consistent(self):
        for row in self.rows:
            expected_page = {
                ("图10-20", "a"): (219, 222),
                ("图10-20", "b"): (219, 222),
                ("图10-20", "c"): (220, 223),
                ("图10-20", "d"): (220, 223),
                ("图10-20", "e"): (220, 223),
                ("图10-21", "a"): (221, 224),
                ("图10-21", "b"): (221, 224),
                ("图10-21", "c"): (221, 224),
                ("图10-21", "d"): (221, 224),
                ("图10-21", "e"): (222, 225),
            }[(row["figure_id"], row["panel"])]
            self.assertEqual(int(row["source_printed_page"]), expected_page[0])
            self.assertEqual(int(row["source_pdf_page"]), expected_page[1])
            self.assertIn(row["axis_y"], ("σFlim_MPa", "σHlim_MPa"))
            self.assertIn("ME/MQ/ML", row["quality_grade_rule"])

    def test_dual_hardness_scale_panels_keep_treatment_conditions(self):
        dual = [
            row for row in self.rows
            if row["axis_x"] == "HRC_and_HV"
        ]
        self.assertEqual(len(dual), 4)
        for row in dual:
            self.assertIn("HRC/HV", row["design_gate"])
            self.assertIn("不得混用", row["design_gate"])
        fig20d = next(row for row in dual if row["figure_id"] == "图10-20" and row["panel"] == "d")
        self.assertIn("J=12 mm", fig20d["source_condition_or_legend"])
        self.assertIn("心部硬度", fig20d["source_condition_or_legend"])

    def test_source_condition_text_preserves_all_heat_treatment_branches(self):
        by_key = {(row["figure_id"], row["panel"]): row for row in self.rows}
        fig20d = by_key[("图10-20", "d")]["source_condition_or_legend"]
        self.assertIn("心部硬度≥30 HRC", fig20d)
        self.assertIn("心部硬度≥25 HRC", fig20d)
        self.assertIn("J=12 mm", fig20d)
        self.assertIn("≥28 HRC", fig20d)
        self.assertIn("<28 HRC", fig20d)
        fig20e = by_key[("图10-20", "e")]["source_condition_or_legend"]
        self.assertIn("不含铝", fig20e)
        self.assertIn("调质后气体渗氮", fig20e)
        self.assertIn("碳氮共渗钢", fig20e)
        fig21d = by_key[("图10-21", "d")]["design_gate"]
        self.assertIn("有效层深", fig21d)
        fig21e = by_key[("图10-21", "e")]["source_condition_or_legend"]
        self.assertIn("碳氮共渗钢", fig21e)
        self.assertIn("HRC/HV", by_key[("图10-21", "e")]["design_gate"])

    def test_bending_limit_cycle_conversion_and_grade_policy_are_explicit(self):
        fig20a = next(
            row for row in self.rows
            if row["figure_id"] == "图10-20" and row["panel"] == "a"
        )
        self.assertIn("70%", fig20a["design_gate"])
        for row in self.rows:
            self.assertEqual(row["quality_grade_rule"], "ME/MQ/ML")
            self.assertTrue(row["source_condition_or_legend"].strip())
            self.assertTrue(row["design_gate"].strip())

    def test_structured_registry_covers_all_panels_and_preserves_unresolved_status(self):
        keys = [(row["figure_id"], row["panel"]) for row in self.registry]
        self.assertEqual(len(keys), 10)
        self.assertEqual(len(set(keys)), 10)
        self.assertEqual(
            set(keys),
            {(f"图10-{figure}", panel) for figure in (20, 21) for panel in "abcde"},
        )
        for row in self.registry:
            self.assertTrue(row["material_families"].strip())
            self.assertTrue(row["hardness_condition"].strip())
            self.assertTrue(row["heat_treatment_condition"].strip())
            self.assertTrue(row["quality_grade_policy"].strip())
            self.assertTrue(row["design_gate"].strip())
        for key in (("图10-20", "d"), ("图10-20", "e"), ("图10-21", "d"), ("图10-21", "e")):
            row = next(item for item in self.registry if (item["figure_id"], item["panel"]) == key)
            self.assertIn("HRC", row["hardness_axis"])
            self.assertIn("不得混用", row["design_gate"])
        fig20d = next(row for row in self.registry if row["figure_id"] == "图10-20" and row["panel"] == "d")
        self.assertIn("J=12 mm", fig20d["hardness_condition"])
        self.assertEqual(fig20d["effective_layer_depth_required"], "是")
        self.assertIn("有效层深", fig20d["design_gate"])
        self.assertNotIn("approved_design_release", ";".join(row["curve_data_status"] for row in self.registry))

    def test_panel_c_partial_trace_status_does_not_imply_full_digitization(self):
        row = next(
            item for item in self.registry
            if item["figure_id"] == "图10-20" and item["panel"] == "c"
        )
        self.assertIn("partial_hough_trace", row["curve_data_status"])
        self.assertIn("material_crosswalk_pending", row["curve_data_status"])
        self.assertIn("不得用于材料选型", row["design_gate"])
        self.assertNotIn("approved_design_release", row["curve_data_status"])

    def test_figure_10_21_panel_c_partial_trace_status_does_not_imply_full_digitization(self):
        row = next(
            item for item in self.registry
            if item["figure_id"] == "图10-21" and item["panel"] == "c"
        )
        self.assertIn("partial_hough_trace", row["curve_data_status"])
        self.assertIn("material_crosswalk_pending", row["curve_data_status"])
        self.assertIn("partial_source_image_crosswalk", row["curve_data_status"])
        self.assertIn("不得用于材料选型", row["design_gate"])
        self.assertNotIn("approved_design_release", row["curve_data_status"])

    def test_material_series_maps_reflect_partial_hough_trace_status(self):
        for filename, figure, panel in (
            ("齿轮图10-20_材料系列与坐标映射.csv", "图10-20", "c"),
            ("齿轮图10-21_材料系列与坐标映射.csv", "图10-21", "c"),
        ):
            with (DATA / filename).open(encoding="utf-8-sig", newline="") as stream:
                rows = list(csv.DictReader(stream))
            row = next(
                item for item in rows
                if item["figure_id"] == figure and item["panel"] == panel
            )
            self.assertIn("partial_hough_trace", row["verification_status"])
            self.assertIn("material_crosswalk_pending", row["verification_status"])
            self.assertIn("not_design_release", row["verification_status"])


    def test_figure_10_21_panel_c_registry_preserves_partial_branch_crosswalk_and_four_families(self):
        registry_row = next(
            row for row in self.registry
            if row["figure_id"] == "图10-21" and row["panel"] == "c"
        )
        expected = {
            "调质合金钢", "调质合金铸钢", "调质碳钢", "调质碳素铸钢"
        }
        self.assertEqual(set(registry_row["material_families"].split("、")), expected)

        with (DATA / "齿轮图10-21_材料系列与坐标映射.csv").open(
            encoding="utf-8-sig", newline=""
        ) as stream:
            mapping = list(csv.DictReader(stream))
        mapping_row = next(
            row for row in mapping
            if row["figure_id"] == "图10-21" and row["panel"] == "c"
        )
        self.assertEqual(set(mapping_row["series_or_legend_text"].split("；")), expected)

        method_path = DATA / "齿轮图10-21_c_左侧局部曲线追踪方法与标定_v1.json"
        method = json.loads(method_path.read_text(encoding="utf-8"))
        self.assertEqual(set(method["legend"]["families"]), expected)
        self.assertEqual(
            method["legend"]["crosswalk_status"],
            "partial_source_image_crosswalk_5_right_3_left_2_left_solid_unresolved_not_design_release",
        )
        self.assertIn("Partial source-image crosswalk v2",
                      method["extraction"]["material_mapping"])

        right_path = DATA / "齿轮图10-21_c_调质钢五条右侧曲线Hough估读_v1.csv"
        left_path = DATA / "齿轮图10-21_c_左侧局部曲线分支源图追踪_v1.csv"
        with right_path.open(encoding="utf-8-sig", newline="") as stream:
            right_rows = list(csv.DictReader(stream))
        self.assertEqual(len(right_rows), 34)
        expected_right = {"ME_upper": "调质合金钢", "ME_mid": "调质合金钢", "MQ_mid": "调质碳钢", "ML_EQ_MQ": "调质合金铸钢", "ML_lower": "调质合金钢"}
        for row in right_rows:
            self.assertEqual(row["material_family_mapping_status"], "source_image_style_family_candidate_verified:" + expected_right[row["curve_id"]])
            self.assertIn("material_crosswalk_partial", row["verification_status"])
            self.assertIn("not_design_release", row["verification_status"])

        with left_path.open(encoding="utf-8-sig", newline="") as stream:
            left_rows = list(csv.DictReader(stream))
        self.assertEqual(len(left_rows), 27)
        self.assertTrue(all("line_style_estimate" in row for row in left_rows))
        self.assertTrue(all("material_family" not in row for row in left_rows))

    def test_figure_10_21_panel_c_legend_style_dictionary_matches_source_review(self):
        method_path = DATA / "齿轮图10-21_c_左侧局部曲线追踪方法与标定_v1.json"
        method = json.loads(method_path.read_text(encoding="utf-8"))
        legend = method["legend"]
        self.assertEqual(
            legend["line_style_to_material_family"],
            {
                "solid_thick": "调质合金钢",
                "dash_dot": "调质合金铸钢",
                "solid_thin": "调质碳钢",
                "dashed": "调质碳素铸钢",
            },
        )
        self.assertEqual(legend["legend_style_dictionary_status"],
                         "source_image_visually_verified")
        self.assertEqual(
            legend["crosswalk_status"],
            "partial_source_image_crosswalk_5_right_3_left_2_left_solid_unresolved_not_design_release",
        )
        review = legend["source_image_review"]
        self.assertEqual(review["source_printed_page"], 221)
        self.assertEqual(review["source_pdf_page"], 224)
        self.assertEqual(review["source_pdf_sha256"],
                         "961199b5931f3f4c09fe6387b295ab814ad7a5a26489eafdc4e54343f686dd00")
        for key in ("page_raster_sha256", "panel_crop_sha256", "legend_crop_sha256"):
            self.assertEqual(len(review[key]), 64)

    def test_all_ten_panel_statuses_match_the_current_trace_inventory(self):
        expected = {
            ("图10-20", "a"): "source_image_trace_30_points_five_curves_legend_crosswalk_resolved_estimate_only_not_design_release",
            ("图10-20", "b"): "source_raster_hough_trace_28_points_four_curves_overlay_reviewed_estimate_only_not_design_release",
            ("图10-20", "c"): "partial_hough_trace_10_branches_57_points_material_crosswalk_pending_partial_source_image_crosswalk_5_right_2_left_3_left_solid_unresolved_not_design_release",
            ("图10-20", "d"): "source_image_centerline_trace_51_points_six_branches_dual_axis_estimate_only_not_design_release",
            ("图10-20", "e"): "source_image_centerline_trace_69_points_eight_branches_dual_axis_estimate_only_not_design_release",
            ("图10-21", "a"): "source_image_centerline_trace_228_points_six_branches_crosschecked_not_design_release",
            ("图10-21", "b"): "source_image_centerline_trace_600dpi_28_points_four_curves_overlay_reviewed_not_design_release",
            ("图10-21", "c"): "partial_hough_trace_5_right_hand_branches_34_points_plus_5_left_fragments_27_points_material_crosswalk_pending_partial_source_image_crosswalk_5_right_3_left_2_left_solid_unresolved_not_design_release",
            ("图10-21", "d"): "partial_six_branch_trace_27_points_carb_3_each_surface_6_each_grid_overlap_not_design_release",
            ("图10-21", "e"): "source_image_centerline_trace_75_points_six_branches_dual_axis_estimate_only_not_design_release",
        }
        by_key = {(row["figure_id"], row["panel"]): row for row in self.rows}
        self.assertEqual(set(by_key), set(expected))
        for key, expected_status in expected.items():
            row = by_key[key]
            self.assertEqual(row["verification_status"], expected_status)
            self.assertTrue(
                "不得设计放行" in row["design_gate"]
                or "不得用于正式材料选型或设计放行" in row["design_gate"]
            )
            self.assertNotIn("approved_design_release", row["verification_status"])

        panel_20a = by_key[("图10-20", "a")]
        self.assertIn("图例映射已复核", panel_20a["design_gate"])
        self.assertNotIn("partial_source_image_crosswalk", panel_20a["verification_status"])

        panel_20b = by_key[("图10-20", "b")]
        panel_21b = by_key[("图10-21", "b")]
        self.assertIn("Hough", panel_20b["design_gate"])
        self.assertIn("历史记录", panel_20b["design_gate"])
        self.assertIn("600 dpi原书源图", panel_21b["design_gate"])
        self.assertIn("历史记录", panel_21b["design_gate"])


    def test_figure_10_18_and_10_19_material_group_captions_match_original_source(self):
        expected = {
            "图10-18": {
                "1": "调质钢；球墨铸铁（珠光体、贝氏体）；珠光体可锻铸铁",
                "2": "渗碳淬火渗碳钢；全齿廓火焰或感应淬火钢；球墨铸铁",
                "3": "渗氮钢；球墨铸铁（铁素体）；灰铸铁；结构钢",
                "4": "氮碳共渗调质钢；渗氮钢",
            },
            "图10-19": {
                "1": "允许一定点蚀的结构钢；调质钢；球墨铸铁（珠光体、贝氏体）；珠光体可锻铸铁；渗碳淬火的渗碳钢",
                "2": "结构钢；调质钢；渗碳淬火钢；全齿廓感应淬火钢；球墨铸铁；珠光体可锻铸铁",
                "3": "灰铸铁；球墨铸铁（铁素体）；渗氮的渗氮钢；调质钢；渗碳钢",
                "4": "氮碳共渗的调质钢；渗氮钢",
            },
        }
        filenames = {
            "图10-18": ("齿轮图10-18_KFN原图中心线追踪_v3_估读.csv", 218, 221, "K_FN"),
            "图10-19": ("齿轮图10-19_KHN原图中心线追踪_v3_估读.csv", 219, 222, "K_HN"),
        }
        for figure_id, (filename, printed_page, pdf_page, factor_name) in filenames.items():
            with (DATA / filename).open(encoding="utf-8-sig", newline="") as stream:
                rows = list(csv.DictReader(stream))
            self.assertTrue(rows)
            groups = {}
            for row in rows:
                groups.setdefault(row["curve_group"], row["applicability"])
                self.assertEqual(row["figure_id"], figure_id)
                self.assertEqual(int(row["source_printed_page"]), printed_page)
                self.assertEqual(int(row["source_pdf_page"]), pdf_page)
                self.assertEqual(row["verification_status"], "source_image_trace_estimate_not_design_release")
            self.assertEqual(set(groups), set(expected[figure_id]))
            for group, caption in expected[figure_id].items():
                self.assertTrue(groups[group].startswith(caption), (figure_id, group))
                self.assertIn("N>Nc网纹区仅按经验取值", groups[group])
                self.assertIn("禁止默认外插", groups[group])
        self.assertNotEqual(filenames["图10-18"][3], filenames["图10-19"][3])


if __name__ == "__main__":
    unittest.main()
