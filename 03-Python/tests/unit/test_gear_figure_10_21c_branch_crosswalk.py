import csv
import unittest
from pathlib import Path

ROOT = next(parent for parent in Path(__file__).resolve().parents if (parent / "07-Mechanical-Knowledge").is_dir())
DATA = ROOT / "07-Mechanical-Knowledge" / "03-公式数据库"
PATH = DATA / "齿轮图10-21_c_分支线型与材料候选交叉表_v1.csv"


def rows():
    with PATH.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


class Figure1021CBranchCrosswalkTests(unittest.TestCase):
    def test_ten_branches_are_registered_without_duplicate_ids(self):
        data = rows()
        self.assertEqual(len(data), 10)
        self.assertEqual(len({row["branch_id"] for row in data}), 10)

    def test_left_dash_dot_and_dashed_fragments_map_only_to_their_legend_families(self):
        data = {row["branch_id"]: row for row in rows()}
        self.assertEqual(data["left_ME_mid"]["material_family_candidate"], "调质合金铸钢")
        self.assertEqual(data["left_ML_EQ_MQ_bottom"]["material_family_candidate"], "调质合金铸钢")
        self.assertEqual(data["left_ML_mid"]["material_family_candidate"], "调质碳素铸钢")
        self.assertTrue(all(data[key]["mapping_status"] == "style_family_candidate_verified" for key in ("left_ME_mid", "left_ML_EQ_MQ_bottom", "left_ML_mid")))

    def test_left_solid_fragments_keep_both_candidates_and_right_branches_stay_pending(self):
        data = {row["branch_id"]: row for row in rows()}
        for key in ("left_MQ_upper", "left_ME_lower"):
            self.assertEqual(data[key]["material_family_candidate"], "调质合金钢|调质碳钢")
            self.assertEqual(data[key]["mapping_status"], "solid_weight_not_resolved_pending")
        for key in ("ME_upper", "ME_mid", "MQ_mid", "ML_EQ_MQ", "ML_lower"):
            self.assertEqual(data[key]["material_family_candidate"], "unknown")
            self.assertEqual(data[key]["mapping_status"], "right_branch_crosswalk_pending")

    def test_panel_registry_keeps_partial_crosswalk_pending_until_all_branches_are_mapped(self):
        registry_path = DATA / "第10章图10-20_10-21面板材料条件与数据状态注册表.csv"
        with registry_path.open(encoding="utf-8-sig", newline="") as stream:
            registry = list(csv.DictReader(stream))
        row = next(item for item in registry if item["figure_id"] == "图10-21" and item["panel"] == "c")
        self.assertIn("partial_hough_trace", row["curve_data_status"])
        self.assertIn("material_crosswalk_pending", row["curve_data_status"])
        self.assertIn("right_pending", row["curve_data_status"])
        self.assertNotIn("approved_design_release", row["curve_data_status"])

    def test_all_rows_keep_source_provenance_and_not_release_scope(self):
        data = rows()
        self.assertTrue(all(row["source_printed_page"] == "221" for row in data))
        self.assertTrue(all(row["source_pdf_page"] == "224" for row in data))
        self.assertTrue(all(row["source_pdf_sha256"] == "961199b5931f3f4c09fe6387b295ab814ad7a5a26489eafdc4e54343f686dd00" for row in data))


if __name__ == "__main__":
    unittest.main()
