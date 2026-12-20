"""Regression checks for the partial, estimate-only Figure 10-21(d) trace."""
import csv
import json
import unittest
from pathlib import Path

ROOT = next(parent for parent in Path(__file__).resolve().parents
            if (parent / "07-Mechanical-Knowledge").is_dir())
DATA = ROOT / "07-Mechanical-Knowledge" / "03-公式数据库"
CSV_PATH = DATA / "齿轮图10-21_d_表面硬化钢及铸钢三分支源图追踪_v1.csv"
METHOD_PATH = DATA / "齿轮图10-21_d_表面硬化钢三分支追踪方法与标定_v1.json"


def rows():
    with CSV_PATH.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def piecewise(pixel, anchors):
    if pixel < anchors[0][0] or pixel > anchors[-1][0]:
        raise ValueError("pixel outside calibration")
    for (p0, v0), (p1, v1) in zip(anchors, anchors[1:]):
        if p0 <= pixel <= p1:
            return v0 + (pixel - p0) * (v1 - v0) / (p1 - p0)
    return anchors[-1][1]


class Figure1021DPartialTraceTests(unittest.TestCase):
    def test_three_thin_solid_branches_and_18_samples(self):
        data = rows()
        self.assertEqual(len(data), 18)
        expected = {"surface_hardened_ME": "ME", "surface_hardened_MQ": "MQ", "surface_hardened_ML": "ML"}
        for curve_id, grade in expected.items():
            curve = [row for row in data if row["curve_id"] == curve_id]
            self.assertEqual(len(curve), 6)
            self.assertEqual({row["quality_grade"] for row in curve}, {grade})
            self.assertEqual({row["material_treatment_family"] for row in curve}, {"表面硬化（火焰或感应淬火）钢和铸钢"})

    def test_source_provenance_and_partial_scope(self):
        method = json.loads(METHOD_PATH.read_text(encoding="utf-8"))
        self.assertEqual(method["source_printed_page"], 221)
        self.assertEqual(method["source_pdf_page"], 224)
        self.assertEqual(method["source_pdf_sha256"], "961199b5931f3f4c09fe6387b295ab814ad7a5a26489eafdc4e54343f686dd00")
        self.assertEqual(method["page_raster"]["sha256"], "0b9520071ef39a2ae4cb816681aa890118d571ea65477b36882e6bc74958409f")
        self.assertEqual(method["crop"]["sha256"], "692fe38b86d8fee2b709d5c87885da6258261ac46c15a772e4c552ede3f64f2f")
        self.assertIn("thick-solid carburized-steel family remains not-digitized", " ".join(method["limits"]))

    def test_hardness_axes_are_separately_reproduced(self):
        method = json.loads(METHOD_PATH.read_text(encoding="utf-8"))
        x_hrc = tuple(tuple(x) for x in method["axis_calibration"]["x_HRC"]["anchors_pixel_value"])
        x_hv = tuple(tuple(x) for x in method["axis_calibration"]["x_HV"]["anchors_pixel_value"])
        y_axis = tuple(tuple(x) for x in method["axis_calibration"]["y_sigma_Hlim_MPa"]["anchors_pixel_value"])
        for row in rows():
            x = float(row["pixel_x_crop_600dpi"])
            y = float(row["pixel_y_crop_600dpi"])
            self.assertAlmostEqual(piecewise(x, x_hrc), float(row["hardness_HRC"]), delta=0.0001)
            self.assertAlmostEqual(piecewise(x, x_hv), float(row["hardness_HV"]), delta=0.001)
            self.assertAlmostEqual(piecewise(y, y_axis), float(row["sigma_Hlim_MPa"]), delta=0.001)

    def test_curve_values_are_monotonic_and_within_chart_bounds(self):
        data = rows()
        for curve_id in {row["curve_id"] for row in data}:
            curve = sorted((row for row in data if row["curve_id"] == curve_id), key=lambda r: int(r["sample_index"]))
            x = [float(r["hardness_HRC"]) for r in curve]
            stress = [float(r["sigma_Hlim_MPa"]) for r in curve]
            self.assertTrue(all(a < b for a, b in zip(x, x[1:])))
            self.assertTrue(all(a < b for a, b in zip(stress, stress[1:])))
            self.assertTrue(all(45 <= value <= 65 for value in x))
            self.assertTrue(all(800 <= value <= 1700 for value in stress))

    def test_uncertainty_and_release_gate(self):
        data = rows()
        self.assertTrue(all(float(r["hardness_uncertainty_HRC"]) > 0 for r in data))
        self.assertTrue(all(float(r["hardness_uncertainty_HV"]) > 0 for r in data))
        self.assertTrue(all(float(r["stress_uncertainty_MPa"]) > 0 for r in data))
        self.assertTrue(all("not_design_release" in r["verification_status"] for r in data))
        method = json.loads(METHOD_PATH.read_text(encoding="utf-8"))
        self.assertIn("not design-release", " ".join(method["limits"]))


if __name__ == "__main__":
    unittest.main()
