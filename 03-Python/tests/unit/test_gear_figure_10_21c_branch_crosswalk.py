import csv
import unittest
from pathlib import Path

ROOT = next(parent for parent in Path(__file__).resolve().parents if (parent / "07-Mechanical-Knowledge").is_dir())
DATA = ROOT / "07-Mechanical-Knowledge" / "03-公式数据库"
PATH = DATA / "齿轮图10-21_c_分支线型与材料候选交叉表_v2.csv"


def rows():
    with PATH.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


class Figure1021CBranchCrosswalkTests(unittest.TestCase):
    def test_ten_branches_are_registered_and_eight_have_material_candidates(self):
        data = rows()
        self.assertEqual(len(data), 10)
        self.assertEqual(len({row["branch_id"] for row in data}), 10)
        self.assertEqual(sum(row["confidence"] != "unresolved" for row in data), 8)

    def test_right_five_branches_match_the_source_legend(self):
        data = {row["branch_id"]: row for row in rows()}
        expected = {
            "ME_upper": ("thick_solid", "调质合金钢"),
            "ME_mid": ("thick_solid", "调质合金钢"),
            "MQ_mid": ("thin_solid", "调质碳钢"),
            "ML_EQ_MQ": ("dash_dot", "调质合金铸钢"),
            "ML_lower": ("thick_solid", "调质合金钢"),
        }
        for branch, pair in expected.items():
            self.assertEqual((data[branch]["line_style"], data[branch]["material_family_candidate"]), pair)

    def test_left_dash_dot_and_dashed_branches_map_to_distinct_families(self):
        data = {row["branch_id"]: row for row in rows()}
        self.assertEqual(data["left_ME_mid"]["material_family_candidate"], "调质合金铸钢")
        self.assertEqual(data["left_ML_EQ_MQ_bottom"]["material_family_candidate"], "调质合金铸钢")
        self.assertEqual(data["left_ML_mid"]["material_family_candidate"], "调质碳素铸钢")
        self.assertEqual(data["left_ML_mid"]["line_style"], "dashed")

    def test_two_left_solid_fragments_remain_dual_candidates(self):
        data = {row["branch_id"]: row for row in rows()}
        for branch in ("left_MQ_upper", "left_ME_lower"):
            self.assertEqual(data[branch]["material_family_candidate"], "调质合金钢|调质碳钢")
            self.assertEqual(data[branch]["confidence"], "unresolved")

    def test_source_page_crop_and_non_release_status_are_preserved(self):
        data = rows()
        for row in data:
            self.assertEqual(row["source_printed_page"], "221")
            self.assertEqual(row["source_pdf_page"], "224")
            self.assertEqual(row["source_pdf_sha256"], "961199b5931f3f4c09fe6387b295ab814ad7a5a26489eafdc4e54343f686dd00")
            self.assertEqual(row["source_page_raster_600dpi_sha256"], "65154608acba050a3ce52aa8c37fbfccf8ffa1b935cc9eda0cb9e7a0ce9ced60")
            self.assertEqual(row["crop_sha256"], "688a59ed332b3a15b10c048fa94a06a07d81f07063ed7fa554ead27b875e86ee")
            self.assertEqual(row["crop_rect_page_px"], "450,2700,1800,5300")
            self.assertEqual(row["status"], "source_image_crosswalk_candidate_not_design_release")


if __name__ == "__main__":
    unittest.main()
