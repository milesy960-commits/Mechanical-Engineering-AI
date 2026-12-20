"""Regression checks for Figure 10-20(d/e) applicability and dual-hardness gates."""
import csv
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "07-Mechanical-Knowledge" / "03-公式数据库"
CSV_PATH = DATA / "齿轮图10-20_d_e_材料处理条件分支门禁_v1.csv"
REGISTRY_PATH = DATA / "第10章图10-20_10-21面板材料条件与数据状态注册表.csv"


def read_rows():
    with CSV_PATH.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


class Figure1020DEConditionGateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = read_rows()

    def test_three_d_and_three_e_condition_branches(self):
        self.assertEqual(len(self.rows), 6)
        self.assertEqual({row["material_line_crosswalk_status"] for row in self.rows}, {"source_legend_mapping_verified_engineering_review_pending"})
        self.assertEqual(Counter(row["panel"] for row in self.rows), {"d": 3, "e": 3})

    def test_d_panel_core_hardness_and_j12_conditions_are_separate(self):
        rows = {row["branch_key"]: row for row in self.rows if row["panel"] == "d"}
        self.assertIn("≥30 HRC", rows["D-CARBURIZED"]["core_hardness_condition"])
        self.assertIn("≥25 HRC", rows["D-SURFACE-HARDENED-J12-GE28"]["core_hardness_condition"])
        self.assertIn("≥28 HRC", rows["D-SURFACE-HARDENED-J12-GE28"]["J_12mm_condition"])
        self.assertIn("<28 HRC", rows["D-SURFACE-HARDENED-J12-LT28"]["J_12mm_condition"])
        for row in rows.values():
            self.assertIn("有效层深", row["effective_layer_depth_condition"])

    def test_e_panel_material_and_heat_treatment_families_are_distinct(self):
        rows = {row["branch_key"]: row for row in self.rows if row["panel"] == "e"}
        self.assertIn("不含铝", rows["E-NITRIDED-STEEL-NO-AL"]["material_family"])
        self.assertIn("调质后气体渗氮", rows["E-NITRIDED-QT-STEEL"]["heat_treatment"])
        self.assertIn("碳氮共渗", rows["E-CARBONITRIDED-STEEL"]["heat_treatment"])

    def test_dual_axis_policy_is_explicit_for_all_branches(self):
        for row in self.rows:
            policy = row["hardness_axis_policy"]
            self.assertIn("HRC", policy)
            self.assertIn("HV", policy)
            self.assertIn("不得混轴", policy)

    def test_panel_registry_keeps_validation_contract_and_dual_axis_gate(self):
        with REGISTRY_PATH.open(encoding="utf-8-sig", newline="") as stream:
            registry = list(csv.DictReader(stream))
        panel_c = next(row for row in registry if row["figure_id"] == "图10-20" and row["panel"] == "c")
        self.assertIn("partial_hough_trace", panel_c["curve_data_status"])
        self.assertIn("不得用于材料选型", panel_c["design_gate"])
        for panel in ("d", "e"):
            row = next(item for item in registry if item["figure_id"] == "图10-20" and item["panel"] == panel)
            self.assertIn("不得混用", row["design_gate"])

    def test_d_and_e_curve_datasets_match_the_condition_gate_and_remain_estimates(self):
        expected = {
            "d": ("齿轮图10-20_d_六分支中心线追踪_v1_估读.csv", 51),
            "e": ("齿轮图10-20_e_八分支中心线追踪_v1_估读.csv", 69),
        }
        for panel, (filename, count) in expected.items():
            with (DATA / filename).open(encoding="utf-8-sig", newline="") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), count)
            self.assertTrue(all(row["figure_id"] == "图10-20" and row["panel"] == panel for row in rows))
            self.assertTrue(all("not_design_release" in row["verification_status"] for row in rows))
            self.assertEqual(len({row["branch_id"] for row in rows}), 6 if panel == "d" else 8)

    def test_source_provenance_and_nonrelease_status(self):
        self.assertEqual({row["source_printed_page"] for row in self.rows}, {"220"})
        self.assertEqual({row["source_pdf_page"] for row in self.rows}, {"223"})
        self.assertEqual({row["source_page_sha256"] for row in self.rows}, {
            "68590780802c726391333fc8f440c4256db2b5a067187a14cdc4c1754ef704ad"
        })
        self.assertEqual(
            {row["verification_status"] for row in self.rows},
            {"conditions_transcribed_curve_traces_complete_120_points_estimate_only_not_design_release"},
        )
        for row in self.rows:
            self.assertAlmostEqual(float(row["crop_match_ncc"]), float(row["crop_match_ncc"]))
            self.assertEqual(len(row["source_crop_sha256"]), 64)


if __name__ == "__main__":
    unittest.main()
