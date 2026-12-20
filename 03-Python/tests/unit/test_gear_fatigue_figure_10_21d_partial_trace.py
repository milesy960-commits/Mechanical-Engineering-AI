"""Regression checks for the six-branch, estimate-only Figure 10-21(d) trace."""
import csv
import json
import unittest
from pathlib import Path

ROOT = next(parent for parent in Path(__file__).resolve().parents if (parent / "07-Mechanical-Knowledge").is_dir())
DATA = ROOT / "07-Mechanical-Knowledge" / "03-公式数据库"
CSV_PATH = DATA / "齿轮图10-21_d_渗碳及表面硬化钢六分支源图追踪_v2.csv"
METHOD_PATH = DATA / "齿轮图10-21_d_渗碳及表面硬化钢六分支追踪方法与标定_v2.json"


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


class Figure1021DFullCandidateTraceTests(unittest.TestCase):
    def test_six_branches_and_27_points(self):
        data = rows()
        self.assertEqual(len(data), 27)
        expected = {
            "carburized_ME": (3, "ME", "渗碳淬火钢"),
            "carburized_MQ": (3, "MQ", "渗碳淬火钢"),
            "carburized_ML": (3, "ML", "渗碳淬火钢"),
            "surface_hardened_ME": (6, "ME", "表面硬化（火焰或感应淬火）钢和铸钢"),
            "surface_hardened_MQ": (6, "MQ", "表面硬化（火焰或感应淬火）钢和铸钢"),
            "surface_hardened_ML": (6, "ML", "表面硬化（火焰或感应淬火）钢和铸钢"),
        }
        for curve_id, (count, grade, family) in expected.items():
            curve = [row for row in data if row["curve_id"] == curve_id]
            self.assertEqual(len(curve), count)
            self.assertEqual({row["quality_grade"] for row in curve}, {grade})
            self.assertEqual({row["material_treatment_family"] for row in curve}, {family})

    def test_source_provenance_and_crop_hash(self):
        method = json.loads(METHOD_PATH.read_text(encoding="utf-8"))
        self.assertEqual(method["source_printed_page"], 221)
        self.assertEqual(method["source_pdf_page"], 224)
        self.assertEqual(method["source_pdf_sha256"], "961199b5931f3f4c09fe6387b295ab814ad7a5a26489eafdc4e54343f686dd00")
        self.assertEqual(method["page_raster"]["sha256"], "0b9520071ef39a2ae4cb816681aa890118d571ea65477b36882e6bc74958409f")
        self.assertEqual(method["crop"]["sha256"], "692fe38b86d8fee2b709d5c87885da6258261ac46c15a772e4c552ede3f64f2f")
        self.assertEqual(method["extraction"]["total_samples"], 27)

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

    def test_curve_hardness_and_stress_are_non_decreasing(self):
        data = rows()
        for curve_id in {row["curve_id"] for row in data}:
            curve = sorted((row for row in data if row["curve_id"] == curve_id), key=lambda row: int(row["sample_index"]))
            hrc = [float(row["hardness_HRC"]) for row in curve]
            stress = [float(row["sigma_Hlim_MPa"]) for row in curve]
            self.assertTrue(all(a <= b for a, b in zip(hrc, hrc[1:])))
            self.assertTrue(all(a <= b for a, b in zip(stress, stress[1:])))
            self.assertTrue(all(45 <= value <= 65 for value in hrc))
            self.assertTrue(all(800 <= value <= 1700 for value in stress))


    def test_carburized_branches_remain_sparse_horizontal_candidates(self):
        data = rows()
        for curve_id in ("carburized_ME", "carburized_MQ", "carburized_ML"):
            curve = sorted(
                (row for row in data if row["curve_id"] == curve_id),
                key=lambda row: int(row["sample_index"]),
            )
            self.assertEqual(len(curve), 3)
            xs = [float(row["pixel_x_crop_600dpi"]) for row in curve]
            stresses = [float(row["sigma_Hlim_MPa"]) for row in curve]
            self.assertEqual(len(set(xs)), 3)
            self.assertTrue(all(b > a for a, b in zip(xs, xs[1:])))
            self.assertLessEqual(max(stresses) - min(stresses), 5.0)
            self.assertTrue(all(
                "estimate_only_not_design_release" in row["verification_status"]
                for row in curve
            ))

    def test_carburized_candidates_are_not_interpolated_into_dense_curves(self):
        data = rows()
        carburized = [row for row in data if row["curve_id"].startswith("carburized_")]
        self.assertEqual(len(carburized), 9)
        for curve_id in ("carburized_ME", "carburized_MQ", "carburized_ML"):
            self.assertEqual(
                {int(row["sample_index"]) for row in carburized if row["curve_id"] == curve_id},
                {1, 2, 3},
            )
        method = json.loads(METHOD_PATH.read_text(encoding="utf-8"))
        self.assertTrue(any(
            "only three sparse points each" in item for item in method["limits"]
        ))

    def test_uncertainty_and_not_release_gate(self):
        data = rows()
        self.assertTrue(all(float(row["hardness_uncertainty_HRC"]) > 0 for row in data))
        self.assertTrue(all(float(row["hardness_uncertainty_HV"]) > 0 for row in data))
        self.assertTrue(all(float(row["stress_uncertainty_MPa"]) > 0 for row in data))
        self.assertTrue(all("not_design_release" in row["verification_status"] for row in data))
        method = json.loads(METHOD_PATH.read_text(encoding="utf-8"))
        self.assertTrue(any("only three sparse points each" in item for item in method["limits"]))


if __name__ == "__main__":
    unittest.main()
