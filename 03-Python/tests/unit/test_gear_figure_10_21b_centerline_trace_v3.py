"""Regression checks for the 600-dpi source-image centerline trace of Fig. 10-21(b)."""
import csv
import json
import unittest
from pathlib import Path

ROOT = next(parent for parent in Path(__file__).resolve().parents if (parent / "07-Mechanical-Knowledge").is_dir())
DATA = ROOT / "07-Mechanical-Knowledge" / "03-公式数据库"
CSV_PATH = DATA / "齿轮图10-21_b_正火处理钢铸钢_600dpi中心线追踪_v3_估读.csv"
METHOD_PATH = DATA / "齿轮图10-21_b_中心线追踪方法与标定_v3.json"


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


class Figure1021BCenterlineTraceV3Tests(unittest.TestCase):
    def test_four_curves_and_28_source_pixels_are_present(self):
        data = rows()
        self.assertEqual(len(data), 28)
        expected = {
            "normalizing_steel_ME": ("正火处理钢", "ME", "thick_solid"),
            "cast_steel_ME": ("铸钢", "ME", "thin_solid"),
            "normalizing_steel_ML_MQ": ("正火处理钢", "ML=MQ", "thick_solid"),
            "cast_steel_ML_MQ": ("铸钢", "ML=MQ", "thin_solid"),
        }
        for curve_id, identity in expected.items():
            curve = [row for row in data if row["curve_id"] == curve_id]
            self.assertEqual(len(curve), 7)
            self.assertEqual({(row["material"], row["quality_grade"], row["line_style_from_legend"]) for row in curve}, {identity})

    def test_source_page_and_crop_provenance(self):
        method = json.loads(METHOD_PATH.read_text(encoding="utf-8"))
        self.assertEqual(method["source_printed_page"], 221)
        self.assertEqual(method["source_pdf_page"], 224)
        self.assertEqual(method["source_pdf_sha256"], "961199b5931f3f4c09fe6387b295ab814ad7a5a26489eafdc4e54343f686dd00")
        self.assertEqual(method["page_raster"]["render_dpi"], 600)
        self.assertEqual(method["page_raster"]["file_sha256"], "0b9520071ef39a2ae4cb816681aa890118d571ea65477b36882e6bc74958409f")
        self.assertEqual(method["crop"]["rectangle_page_px"], [2300, 200, 3900, 2500])
        self.assertEqual(method["crop"]["crop_file_sha256"], "9936b31ce05afaaf4cc0f42bfb3cd3c1a66e9b8c550e3fcd1385916cf2784a18")

    def test_axis_calibration_reproduces_all_28_rows(self):
        method = json.loads(METHOD_PATH.read_text(encoding="utf-8"))
        x = tuple(tuple(item) for item in method["axis_calibration"]["x_HBW"]["anchors_crop_px"])
        y = tuple(tuple(item) for item in method["axis_calibration"]["y_sigma_Hlim_MPa"]["anchors_crop_px"])
        for row in rows():
            self.assertAlmostEqual(piecewise(float(row["pixel_x_crop_600dpi"]), x), float(row["hardness_HBW"]), delta=0.001)
            self.assertAlmostEqual(piecewise(float(row["pixel_y_crop_600dpi"]), y), float(row["sigma_Hlim_MPa"]), delta=0.001)
            self.assertEqual(int(row["pixel_x_page_600dpi"]), 2300 + int(row["pixel_x_crop_600dpi"]))
            self.assertAlmostEqual(float(row["pixel_y_page_600dpi"]), 200 + float(row["pixel_y_crop_600dpi"]), delta=0.001)

    def test_each_curve_is_monotone_with_positive_uncertainty_and_no_release(self):
        data = rows()
        for curve_id in {row["curve_id"] for row in data}:
            curve = sorted((row for row in data if row["curve_id"] == curve_id), key=lambda row: int(row["sample_index"]))
            hardness = [float(row["hardness_HBW"]) for row in curve]
            stress = [float(row["sigma_Hlim_MPa"]) for row in curve]
            self.assertTrue(all(a < b for a, b in zip(hardness, hardness[1:])))
            self.assertTrue(all(a < b for a, b in zip(stress, stress[1:])))
        self.assertTrue(all(float(row["hardness_uncertainty_HBW"]) > 0 for row in data))
        self.assertTrue(all(float(row["stress_uncertainty_MPa"]) > 0 for row in data))
        self.assertTrue(all("not_design_release" in row["verification_status"] for row in data))

    def test_v3_centerlines_remain_within_seven_pixels_of_v2_seed_fits(self):
        method = json.loads(METHOD_PATH.read_text(encoding="utf-8"))
        fits = {item["curve_id"]: item for item in method["cross_check_against_v2_endpoint_fits"]["fits"]}
        residuals = []
        for row in rows():
            fit = fits[row["curve_id"]]
            x = float(row["pixel_x_crop_600dpi"])
            expected_y = float(fit["slope"]) * x + 2.0 * float(fit["intercept"])
            residuals.append(abs(float(row["pixel_y_crop_600dpi"]) - expected_y))
        self.assertLessEqual(max(residuals), 7.0)
        self.assertAlmostEqual(sum(residuals) / len(residuals), 3.026, delta=0.02)


if __name__ == "__main__":
    unittest.main()
