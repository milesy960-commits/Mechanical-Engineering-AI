import csv
import math
import unittest
from pathlib import Path

ROOT = next(parent for parent in Path(__file__).resolve().parents if (parent / "07-Mechanical-Knowledge").is_dir())
DATA = ROOT / "07-Mechanical-Knowledge" / "03-公式数据库"
PATH = DATA / "齿轮图10-21_e_六分支中心线追踪_v1_估读.csv"
METHOD = DATA / "齿轮图10-21_e_六分支中心线追踪方法与双轴标定_v1.json"


def rows():
    with PATH.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def axis_value(pixel, anchors):
    for (p0, v0), (p1, v1) in zip(anchors, anchors[1:]):
        if p0 <= pixel <= p1:
            return v0 + (pixel - p0) * (v1 - v0) / (p1 - p0)
    raise ValueError("pixel outside calibrated axis")


class Figure1021ECenterlineTraceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import json
        cls.meta = json.loads(METHOD.read_text(encoding="utf-8"))
        cls.data = rows()

    def test_six_branches_and_75_points_have_expected_counts(self):
        expected = {
            "E-NITRIDED-QT-STEEL-ME-MQ": 13,
            "E-NITRIDED-STEEL-NO-AL-ML": 9,
            "E-NITRIDED-STEEL-NO-AL-MQ": 13,
            "E-NITRIDED-QT-STEEL-ML": 6,
            "E-CARBONITRIDED-STEEL-ME-EQ-MQ": 18,
            "E-CARBONITRIDED-STEEL-ML": 16,
        }
        self.assertEqual(len(self.data), 75)
        self.assertEqual({key: sum(r["branch_id"] == key for r in self.data) for key in expected}, expected)

    def test_source_legend_material_treatment_and_shared_labels_are_preserved(self):
        expected = {
            "E-NITRIDED-QT-STEEL-ME-MQ": ("调质钢", "dash_dot", "ME|MQ"),
            "E-NITRIDED-STEEL-NO-AL-ML": ("渗氮钢（不含铝）", "solid", "ML"),
            "E-NITRIDED-STEEL-NO-AL-MQ": ("渗氮钢（不含铝）", "solid", "MQ"),
            "E-NITRIDED-QT-STEEL-ML": ("调质钢", "dash_dot", "ML"),
            "E-CARBONITRIDED-STEEL-ME-EQ-MQ": ("碳氮共渗钢", "dashed", "ME=MQ"),
            "E-CARBONITRIDED-STEEL-ML": ("碳氮共渗钢", "dashed", "ML"),
        }
        for key, values in expected.items():
            row = next(r for r in self.data if r["branch_id"] == key)
            self.assertEqual((row["material_family"], row["legend_line_style"], row["quality_grade_label"]), values)
        self.assertEqual(self.meta["extraction"]["branch_count"], 6)
        self.assertEqual(self.meta["extraction"]["total_sample_count"], 75)

    def test_dual_hardness_axes_reproduce_pixels_without_hardness_extrapolation(self):
        xa = self.meta["axis_calibration"]["x_HRC"]["anchors_crop_px"]
        xb = self.meta["axis_calibration"]["x_HV"]["anchors_crop_px"]
        ya = self.meta["axis_calibration"]["y_sigma_Hlim_MPa"]["anchors_crop_px"]
        for row in self.data:
            x, y = float(row["pixel_x_crop"]), float(row["pixel_y_crop"])
            self.assertAlmostEqual(axis_value(x, xb), float(row["hardness_HV"]), delta=0.001)
            self.assertAlmostEqual(axis_value(y, ya), float(row["sigma_Hlim_MPa"]), delta=0.002)
            if x <= 960:
                self.assertTrue(row["hardness_HRC"])
                self.assertAlmostEqual(axis_value(x, xa), float(row["hardness_HRC"]), delta=0.001)
            else:
                self.assertEqual(row["hardness_HRC"], "")
                self.assertEqual(row["axis_reading_status"], "HV_only_HRC_outside_printed_ticks_no_extrapolation")

    def test_each_branch_is_monotonic_or_flat_and_uncertainties_are_positive(self):
        for branch in {r["branch_id"] for r in self.data}:
            curve = sorted((r for r in self.data if r["branch_id"] == branch), key=lambda r: int(r["sample_index"]))
            stress = [float(r["sigma_Hlim_MPa"]) for r in curve]
            hardness = [float(r["hardness_HV"]) for r in curve]
            self.assertTrue(all(a <= b for a, b in zip(stress, stress[1:])))
            self.assertTrue(all(a < b for a, b in zip(hardness, hardness[1:])))
            for row in curve:
                for key in ("hardness_HV_uncertainty", "sigma_Hlim_uncertainty"):
                    self.assertGreater(float(row[key]), 0)
                    self.assertTrue(math.isfinite(float(row[key])))

    def test_provenance_and_non_release_status_are_fixed(self):
        self.assertEqual(self.meta["source_printed_page"], 222)
        self.assertEqual(self.meta["source_pdf_page"], 225)
        self.assertEqual(self.meta["source_pdf_sha256"], "961199b5931f3f4c09fe6387b295ab814ad7a5a26489eafdc4e54343f686dd00")
        self.assertEqual(self.meta["source_page_raster"]["sha256"], "370a58757c00a55fef411b7d3f280928fa0f554d9a49a27f68cbcd473220aa57")
        self.assertEqual(self.meta["source_crop"]["rectangle_page_px"], [1435, 535, 3060, 2210])
        self.assertEqual(self.meta["source_crop"]["file_sha256"], "ac4060185cd6c6cc417fd141fc2e26a7e90e4c02cf7bd14f3276658a3fc133ef")
        self.assertTrue(all("not_design_release" in r["verification_status"] for r in self.data))


if __name__ == "__main__":
    unittest.main()
