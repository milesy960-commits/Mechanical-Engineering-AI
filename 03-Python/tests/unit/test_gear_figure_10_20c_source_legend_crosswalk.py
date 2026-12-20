"""Regression checks for the original-raster material crosswalk of Fig. 10-20(c)."""
import csv
import unittest
from pathlib import Path

ROOT = next(parent for parent in Path(__file__).resolve().parents if (parent / "07-Mechanical-Knowledge").is_dir())
DATA = ROOT / "07-Mechanical-Knowledge" / "03-公式数据库"
CROSSWALK = DATA / "齿轮图10-20_c_材料线型分支交叉核验_v2.csv"
REGISTRY = DATA / "第10章图10-20_10-21面板材料条件与数据状态注册表.csv"
MAPPING = DATA / "齿轮图10-20_材料系列与坐标映射.csv"


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


class Figure1020CSourceLegendCrosswalkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = read_csv(CROSSWALK)

    def test_all_ten_branches_have_unique_rows_and_preserve_labels(self):
        self.assertEqual(len(self.rows), 10)
        self.assertEqual(len({r["branch_id"] for r in self.rows}), 10)
        self.assertEqual({r["side"] for r in self.rows}, {"left", "right"})
        self.assertEqual({r["quality_grade_label"] for r in self.rows}, {"ME", "MQ", "ML=MQ", "ML"})

    def test_right_five_branches_match_thick_and_thin_solid_legend(self):
        right = {r["branch_id"]: r for r in self.rows if r["side"] == "right"}
        for branch in ("ME_upper", "MQ", "ML"):
            self.assertEqual(right[branch]["line_style"], "thick_solid")
            self.assertEqual(right[branch]["material_family_candidate"], "调质合金钢")
            self.assertEqual(right[branch]["branch_median_width_px"], "8")
        for branch in ("ME_mid", "ML_EQ_MQ"):
            self.assertEqual(right[branch]["line_style"], "thin_solid")
            self.assertEqual(right[branch]["material_family_candidate"], "调质合金铸钢")
            self.assertEqual(right[branch]["branch_median_width_px"], "6")

    def test_left_dash_dot_and_dashed_families_are_distinguished(self):
        left = {r["branch_id"]: r for r in self.rows if r["side"] == "left"}
        self.assertEqual(left["left_MQ_lower_dashed"]["line_style"], "dash_dot")
        self.assertEqual(left["left_MQ_lower_dashed"]["material_family_candidate"], "调质碳钢")
        self.assertEqual(left["left_ML_EQ_MQ_dashed"]["line_style"], "dashed")
        self.assertEqual(left["left_ML_EQ_MQ_dashed"]["material_family_candidate"], "调质碳素铸钢")

    def test_three_left_solid_fragments_keep_dual_candidates(self):
        left = {r["branch_id"]: r for r in self.rows if r["side"] == "left"}
        for branch in ("left_ME_upper", "left_ME_lower_solid", "left_ML_solid"):
            self.assertEqual(left[branch]["material_family_candidate"], "调质合金钢|调质合金铸钢")
            self.assertEqual(left[branch]["confidence"], "unresolved")
            self.assertIn("not_design_release", left[branch]["status"])

    def test_crop_rectangle_is_one_csv_field_and_preserves_column_alignment(self):
        self.assertTrue(all(r["crop_rect_page_px"] == "1480,660,3360,2300" for r in self.rows))
        self.assertTrue(all(r["confidence"] in {"high", "medium", "unresolved"} for r in self.rows))

    def test_source_and_release_gate_are_preserved_across_registry_files(self):
        for r in self.rows:
            self.assertEqual(r["printed_page"], "220")
            self.assertEqual(r["pdf_page"], "223")
            self.assertEqual(r["pdf_sha256"], "961199b5931f3f4c09fe6387b295ab814ad7a5a26489eafdc4e54343f686dd00")
            self.assertEqual(r["page_raster_600dpi_sha256"], "e46681dc5d16e30a5893d11e3d9d6c9bfe3f0874a3dd3138fb4cfa429b784987")
        reg = next(r for r in read_csv(REGISTRY) if r["figure_id"] == "图10-20" and r["panel"] == "c")
        self.assertIn("partial_source_image_crosswalk", reg["curve_data_status"])
        self.assertIn("not_design_release", reg["curve_data_status"])
        mapping = next(r for r in read_csv(MAPPING) if r["figure_id"] == "图10-20" and r["panel"] == "c")
        self.assertIn("partial_source_image_crosswalk", mapping["verification_status"])
        self.assertIn("not_design_release", mapping["verification_status"])


if __name__ == "__main__":
    unittest.main()
