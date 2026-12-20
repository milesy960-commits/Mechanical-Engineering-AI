"""Regression checks for the estimate-only left-side trace of Figure 10-21(c)."""
import csv
import json
import unittest
from pathlib import Path

ROOT = next(
    parent for parent in Path(__file__).resolve().parents
    if (parent / "07-Mechanical-Knowledge").is_dir()
)
DATA = ROOT / "07-Mechanical-Knowledge" / "03-公式数据库"
FILENAME = "齿轮图10-21_c_左侧局部曲线分支源图追踪_v1.csv"
METHOD = DATA / "齿轮图10-21_c_左侧局部曲线追踪方法与标定_v1.json"


def load_rows():
    with (DATA / FILENAME).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def piecewise(pixel, anchors):
    if pixel < anchors[0][0] or pixel > anchors[-1][0]:
        raise ValueError("pixel outside calibration")
    for (p0, v0), (p1, v1) in zip(anchors, anchors[1:]):
        if p0 <= pixel <= p1:
            return v0 + (pixel - p0) * (v1 - v0) / (p1 - p0)
    return anchors[-1][1]


class Figure1021CLeftTraceTests(unittest.TestCase):
    def test_five_branches_and_27_source_samples(self):
        rows = load_rows()
        expected = {
            "left_MQ_upper": (6, "MQ"),
            "left_ME_mid": (6, "ME"),
            "left_ML_mid": (6, "ML"),
            "left_ME_lower": (5, "ME"),
            "left_ML_EQ_MQ_bottom": (4, "ML=MQ"),
        }
        self.assertEqual(len(rows), 27)
        for curve_id, (count, grade) in expected.items():
            curve = [row for row in rows if row["curve_id"] == curve_id]
            self.assertEqual(len(curve), count)
            self.assertEqual({row["quality_grade_label"] for row in curve}, {grade})
            self.assertEqual([int(row["sample_index"]) for row in curve], list(range(1, count + 1)))

    def test_source_pages_and_hash_provenance_are_complete(self):
        rows = load_rows()
        method = json.loads(METHOD.read_text(encoding="utf-8"))
        self.assertEqual(method["source_printed_page"], 221)
        self.assertEqual(method["source_pdf_page"], 224)
        self.assertEqual(method["source_pdf_sha256"], "961199b5931f3f4c09fe6387b295ab814ad7a5a26489eafdc4e54343f686dd00")
        self.assertEqual(method["page_raster"]["sha256"], "0b9520071ef39a2ae4cb816681aa890118d571ea65477b36882e6bc74958409f")
        self.assertEqual(method["crop"]["sha256"], "317f2698ff09eff989665e9ea74ad0f681f88683412fe924dc8487123e81fa6e")

    def test_pixel_coordinates_reproduce_declared_hbw_and_stress(self):
        rows = load_rows()
        x_axis = ((64, 100), (480, 200), (900, 300), (1320, 400))
        y_axis = ((160, 1100), (390, 1000), (600, 900), (820, 800), (1040, 700),
                  (1260, 600), (1480, 500), (1700, 400), (1920, 300), (2140, 250))
        for row in rows:
            x = float(row["pixel_x_crop_600dpi"])
            y = float(row["pixel_y_crop_600dpi"])
            self.assertAlmostEqual(piecewise(x, x_axis), float(row["hardness_HBW"]), delta=0.0001)
            self.assertAlmostEqual(piecewise(y, y_axis), float(row["sigma_Hlim_MPa"]), delta=0.0001)
            self.assertTrue(0 <= x < 1360)
            self.assertTrue(0 <= y < 2440)

    def test_each_visible_branch_is_monotonic_without_extrapolation(self):
        rows = load_rows()
        for curve_id in {row["curve_id"] for row in rows}:
            curve = sorted((row for row in rows if row["curve_id"] == curve_id),
                           key=lambda row: int(row["sample_index"]))
            x = [float(row["hardness_HBW"]) for row in curve]
            stress = [float(row["sigma_Hlim_MPa"]) for row in curve]
            self.assertTrue(all(a < b for a, b in zip(x, x[1:])))
            self.assertTrue(all(a < b for a, b in zip(stress, stress[1:])))
            self.assertTrue(all(100 <= value <= 400 for value in x))
            self.assertTrue(all(250 <= value <= 1100 for value in stress))

    def test_uncertainty_and_material_release_gates_are_preserved(self):
        rows = load_rows()
        self.assertTrue(all(float(row["hardness_uncertainty_HBW"]) > 0 for row in rows))
        self.assertTrue(all(float(row["stress_uncertainty_MPa"]) > 0 for row in rows))
        self.assertTrue(all(int(row["centerline_pixel_count_in_pick_window"]) > 0 for row in rows))
        method = json.loads(METHOD.read_text(encoding="utf-8"))
        self.assertIn("Partial source-image crosswalk v2",
                      method["extraction"]["material_mapping"])
        self.assertIn("two left solid fragments remain ambiguous",
                      method["extraction"]["material_mapping"])
        self.assertTrue(any("estimate-only" in item and "not-design-release" in item for item in method["limits"]))


if __name__ == "__main__":
    unittest.main()
