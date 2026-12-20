import csv
import unittest
from pathlib import Path

ROOT = next(parent for parent in Path(__file__).resolve().parents if (parent / "07-Mechanical-Knowledge").is_dir())
DATA = ROOT / "07-Mechanical-Knowledge" / "03-公式数据库"
PATH = DATA / "齿轮图10-21_e_材料线型与ME_MQ_ML分支清单_v1.csv"


def rows():
    with PATH.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


class Figure1021EBranchInventoryTests(unittest.TestCase):
    def test_six_visible_branch_entries_and_three_material_families(self):
        data = rows()
        self.assertEqual(len(data), 6)
        self.assertEqual(len({row["branch_id"] for row in data}), 6)
        self.assertEqual({row["material_family"] for row in data}, {"渗氮钢（不含铝）", "调质钢", "碳氮共渗钢"})

    def test_line_styles_map_to_the_source_legend_without_merging_families(self):
        data = rows()
        expected = {
            "solid": "渗氮钢（不含铝）",
            "dash_dot": "调质钢",
            "dashed": "碳氮共渗钢",
        }
        for row in data:
            self.assertEqual(row["material_family"], expected[row["legend_line_style"]])
        self.assertEqual({row["legend_line_style"] for row in data}, set(expected))

    def test_quality_labels_preserve_shared_and_unresolved_annotations(self):
        data = rows()
        self.assertEqual(sum(row["visible_quality_label"] == "ME=MQ" for row in data), 1)
        top = next(row for row in data if row["branch_id"] == "E-NITRIDED-QT-STEEL-ME-MQ")
        self.assertEqual(top["visible_quality_label"], "ME|MQ")
        self.assertIn("不擅自拆成两条独立数值曲线", top["quality_label_relationship"])

    def test_provenance_and_non_release_state(self):
        data = rows()
        self.assertTrue(all(row["source_printed_page"] == "222" for row in data))
        self.assertTrue(all(row["source_pdf_page"] == "225" for row in data))
        self.assertTrue(all(row["source_pdf_sha256"] == "961199b5931f3f4c09fe6387b295ab814ad7a5a26489eafdc4e54343f686dd00" for row in data))
        self.assertTrue(all(row["verification_status"] == "source_image_centerline_trace_75_points_six_branches_dual_axis_estimate_only_not_design_release" for row in data))


if __name__ == "__main__":
    unittest.main()
