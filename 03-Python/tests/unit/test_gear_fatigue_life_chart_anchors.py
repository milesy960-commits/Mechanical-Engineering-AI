"""Structural tests for manually read Chapter 10 fatigue-life chart anchors."""
import csv
import unittest
from pathlib import Path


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
                self.assertTrue(all(row["verification_status"] == "legend_transcribed_no_numeric_curve_data" for row in rows))
                self.assertEqual(
                    {row["source_printed_pages"] for row in rows},
                    set(printed_pages.split(",")),
                )
                self.assertEqual(
                    {row["source_pdf_pages"] for row in rows},
                    set(pdf_pages.split(",")),
                )


if __name__ == "__main__":
    unittest.main()
