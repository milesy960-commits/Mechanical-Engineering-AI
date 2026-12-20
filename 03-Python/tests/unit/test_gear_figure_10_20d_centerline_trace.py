import csv
import math
import unittest
from pathlib import Path

ROOT = next(parent for parent in Path(__file__).resolve().parents if (parent / "07-Mechanical-Knowledge").is_dir())
DATA = ROOT / "07-Mechanical-Knowledge" / "03-公式数据库"
PATH = DATA / "齿轮图10-20_d_六分支中心线追踪_v1_估读.csv"
METHOD = DATA / "齿轮图10-20_d_六分支中心线追踪方法与双轴标定_v1.json"


def rows():
    with PATH.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def axis_value(pixel, anchors):
    for (p0, v0), (p1, v1) in zip(anchors, anchors[1:]):
        if p0 <= pixel <= p1:
            return v0 + (pixel - p0) * (v1 - v0) / (p1 - p0)
    raise ValueError("pixel outside calibrated axis")


class Figure1020DCenterlineTraceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import json
        cls.meta = json.loads(METHOD.read_text(encoding="utf-8"))
        cls.data = rows()

    def test_six_branches_and_51_points_have_expected_counts(self):
        expected = {"carburized_steel_ME": 7, "carburized_steel_MQ": 8, "carburized_steel_ML": 9, "surface_hardened_ME": 9, "surface_hardened_MQ": 9, "surface_hardened_ML": 9}
        self.assertEqual(len(self.data), 51)
        self.assertEqual({key: sum(r["branch_id"] == key for r in self.data) for key in expected}, expected)

    def test_material_families_styles_and_grade_labels_are_not_crossed(self):
        for row in self.data:
            if row["branch_id"].startswith("carburized"):
                self.assertEqual((row["material_family"], row["legend_line_style"]), ("渗碳钢", "thick_solid"))
            else:
                self.assertEqual((row["material_family"], row["legend_line_style"]), ("表面硬化钢和铸钢", "thin_solid"))
            self.assertIn(row["quality_grade_label"], {"ME", "MQ", "ML"})
        self.assertEqual(self.meta["applicability"]["carburized_steel_core_hardness"], "心部硬度≥30 HRC")
        self.assertEqual(self.meta["applicability"]["surface_hardening_core_hardness"], "心部硬度≥25 HRC")
        self.assertEqual(set(self.meta["applicability"]["J_12mm_conditions"]), {"J=12 mm时≥28 HRC", "J=12 mm时<28 HRC"})

    def test_dual_hardness_and_stress_axes_reproduce_stored_values(self):
        xa=self.meta["axis_calibration"]["x_HRC"]["anchors_crop_px"]
        xb=self.meta["axis_calibration"]["x_HV"]["anchors_crop_px"]
        ya=self.meta["axis_calibration"]["y_sigma_Flim_MPa"]["anchors_crop_px"]
        for row in self.data:
            x,y=float(row["pixel_x_crop"]),float(row["pixel_y_crop"])
            self.assertAlmostEqual(axis_value(x,xb),float(row["hardness_HV"]),delta=0.001)
            self.assertAlmostEqual(axis_value(y,ya),float(row["sigma_Flim_MPa"]),delta=0.002)
            if 500<=x<=1700:
                self.assertTrue(row["hardness_HRC"])
                self.assertAlmostEqual(axis_value(x,xa),float(row["hardness_HRC"]),delta=0.001)
            else:
                self.assertEqual(row["hardness_HRC"],"")

    def test_vertical_terminal_step_is_preserved_not_smoothed(self):
        mq=[r for r in self.data if r["branch_id"]=="carburized_steel_MQ"]
        self.assertEqual(mq[-1]["sample_role"],"vertical_terminal_segment")
        self.assertEqual(mq[-1]["pixel_x_crop"],mq[-2]["pixel_x_crop"])
        self.assertGreater(float(mq[-2]["sigma_Flim_MPa"]),float(mq[-1]["sigma_Flim_MPa"]))
        self.assertIn("not smoothed",self.meta["extraction"]["terminal_step_policy"])

    def test_source_provenance_and_no_release_gate(self):
        self.assertEqual(self.meta["source_printed_page"],220)
        self.assertEqual(self.meta["source_pdf_page"],223)
        self.assertEqual(self.meta["source_pdf_sha256"],"961199b5931f3f4c09fe6387b295ab814ad7a5a26489eafdc4e54343f686dd00")
        self.assertEqual(self.meta["source_page_raster"]["sha256"],"e46681dc5d16e30a5893d11e3d9d6c9bfe3f0874a3dd3138fb4cfa429b784987")
        self.assertEqual(self.meta["source_crop"]["rectangle_page_px"],[1300,1800,3300,3900])
        self.assertEqual(self.meta["source_crop"]["file_sha256"],"c26a9861bed728190956699a9f112a2ed40762d8d071d489652e41e773c562bc")
        self.assertTrue(all("not_design_release" in r["verification_status"] for r in self.data))
        for row in self.data: self.assertTrue(math.isfinite(float(row["sigma_Flim_MPa"])))


if __name__ == "__main__":
    unittest.main()
