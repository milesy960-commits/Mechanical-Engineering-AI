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


if __name__ == "__main__":
    unittest.main()
