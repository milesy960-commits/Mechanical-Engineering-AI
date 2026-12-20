import csv
import math
import unittest
from pathlib import Path

ROOT = next(parent for parent in Path(__file__).resolve().parents if (parent / "07-Mechanical-Knowledge").is_dir())
DATA = ROOT / "07-Mechanical-Knowledge" / "03-公式数据库"
PATH = DATA / "齿轮图10-20_e_八分支中心线追踪_v1_估读.csv"
METHOD = DATA / "齿轮图10-20_e_八分支中心线追踪方法与双轴标定_v1.json"


def rows():
    with PATH.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def axis_value(pixel, anchors):
    for (p0, v0), (p1, v1) in zip(anchors, anchors[1:]):
        if p0 <= pixel <= p1:
            return v0 + (pixel - p0) * (v1 - v0) / (p1 - p0)
    raise ValueError("pixel outside calibrated axis")


class Figure1020ECenterlineTraceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import json
        cls.meta = json.loads(METHOD.read_text(encoding="utf-8"))
        cls.data = rows()

    def test_eight_branches_and_69_points_have_expected_counts(self):
        expected = {"nitrided_no_al_ME": 7, "nitrided_no_al_MQ": 7, "nitrided_no_al_ML": 7, "tempered_gas_nitrided_ME": 8, "tempered_gas_nitrided_MQ": 8, "tempered_gas_nitrided_ML": 8, "carbonitrided_forged_ME_EQ_MQ": 12, "carbonitrided_forged_ML": 12}
        self.assertEqual(len(self.data), 69)
        self.assertEqual({key: sum(r["branch_id"] == key for r in self.data) for key in expected}, expected)

    def test_material_state_line_style_and_shared_grade_are_preserved(self):
        for row in self.data:
            if row["branch_id"].startswith("nitrided_no_al"):
                self.assertEqual((row["material_family"], row["legend_line_style"]), ("调质后气体渗氮的渗氮钢（不含铝）", "thick_solid"))
            elif row["branch_id"].startswith("tempered_gas_nitrided"):
                self.assertEqual((row["material_family"], row["legend_line_style"]), ("调质后气体渗氮的调质钢", "thin_solid"))
            else:
                self.assertEqual((row["material_family"], row["legend_line_style"]), ("调质或正火的碳氮共渗锻钢", "dash_dot"))
        self.assertEqual({r["quality_grade_label"] for r in self.data if r["branch_id"] == "carbonitrided_forged_ME_EQ_MQ"}, {"ME=MQ"})

    def test_hardness_axes_and_stress_axis_reproduce_stored_values_without_extrapolation(self):
        xa=self.meta["axis_calibration"]["x_HRC"]["anchors_crop_px"]
        xb=self.meta["axis_calibration"]["x_HV"]["anchors_crop_px"]
        ya=self.meta["axis_calibration"]["y_sigma_Flim_MPa"]["anchors_crop_px"]
        for row in self.data:
            x,y=float(row["pixel_x_crop"]),float(row["pixel_y_crop"])
            self.assertAlmostEqual(axis_value(y,ya),float(row["sigma_Flim_MPa"]),delta=0.002)
            if 200<=x<=1110:
                self.assertTrue(row["hardness_HRC"])
                self.assertAlmostEqual(axis_value(x,xa),float(row["hardness_HRC"]),delta=0.001)
            else:
                self.assertEqual(row["hardness_HRC"],"")
            if 200<=x<=1760:
                self.assertTrue(row["hardness_HV"])
                self.assertAlmostEqual(axis_value(x,xb),float(row["hardness_HV"]),delta=0.001)
            else:
                self.assertEqual(row["hardness_HV"],"")

    def test_source_provenance_and_non_release_gate(self):
        self.assertEqual(self.meta["extraction"]["total_sample_count"], 69)
        self.assertEqual(sum(self.meta["extraction"]["branch_sample_counts"].values()), 69)
        self.assertTrue(any("69 points" in item for item in self.meta["limits"]))
        self.assertFalse(any("61 points" in item for item in self.meta["limits"]))
        self.assertEqual(self.meta["source_printed_page"],220)
        self.assertEqual(self.meta["source_pdf_page"],223)
        self.assertEqual(self.meta["source_pdf_sha256"],"961199b5931f3f4c09fe6387b295ab814ad7a5a26489eafdc4e54343f686dd00")
        self.assertEqual(self.meta["source_page_raster"]["sha256"],"e46681dc5d16e30a5893d11e3d9d6c9bfe3f0874a3dd3138fb4cfa429b784987")
        self.assertEqual(self.meta["source_crop"]["rectangle_page_px"],[1300,3600,3300,5600])
        self.assertEqual(self.meta["source_crop"]["file_sha256"],"9c719bab0f045ebdcd4abd33b9960fab037094017c13327beb85244c929ce6d9")
        self.assertTrue(all("not_design_release" in r["verification_status"] for r in self.data))
        self.assertTrue(all(math.isfinite(float(r["sigma_Flim_MPa"])) for r in self.data))


if __name__ == "__main__":
    unittest.main()
