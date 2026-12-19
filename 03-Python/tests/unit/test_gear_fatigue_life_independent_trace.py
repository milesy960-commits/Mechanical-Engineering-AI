"""Provenance and coordinate checks for independently traced Chapter 10 life charts."""
import csv
import json
import math
import unittest
from pathlib import Path


ROOT = next(
    parent for parent in Path(__file__).resolve().parents
    if (parent / "07-Mechanical-Knowledge").is_dir()
)
DATA = ROOT / "07-Mechanical-Knowledge" / "03-公式数据库"


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def interpolate_pixel_to_axis(pixel, anchors, *, log=False):
    for (v0, p0), (v1, p1) in zip(anchors, anchors[1:]):
        if min(p0, p1) <= pixel <= max(p0, p1):
            if log:
                value = math.log10(v0) + (pixel - p0) * (
                    math.log10(v1) - math.log10(v0)
                ) / (p1 - p0)
                return 10 ** value
            return v0 + (pixel - p0) * (v1 - v0) / (p1 - p0)
    raise ValueError("pixel outside calibration anchors")


class GearFatigueLifeIndependentTraceTests(unittest.TestCase):
    FIGURES = (
        ("10-18", "K_FN_estimate", "齿轮图10-18_KFN独立中心线追踪估读_v1.csv",
         "齿轮图10-18_KFN独立中心线追踪估读_v1_方法与标定.json", 218, 221),
        ("10-19", "K_HN_estimate", "齿轮图10-19_KHN独立中心线追踪估读_v1.csv",
         "齿轮图10-19_KHN独立中心线追踪估读_v1_方法与标定.json", 219, 222),
    )

    def test_both_figures_have_four_groups_and_28_samples(self):
        for figure, factor, csv_name, meta_name, printed, pdf in self.FIGURES:
            rows = read_csv(DATA / csv_name)
            with self.subTest(figure=figure):
                self.assertEqual(len(rows), 28)
                self.assertEqual({row["curve_group"] for row in rows}, {"1", "2", "3", "4"})
                self.assertEqual({row["source_printed_page"] for row in rows}, {str(printed)})
                self.assertEqual({row["source_pdf_page"] for row in rows}, {str(pdf)})
                self.assertEqual(
                    {row["verification_status"] for row in rows},
                    {"independent_pixel_centerline_trace_estimate_not_design_release"},
                )

    def test_centerline_pixels_reproduce_axis_values(self):
        for figure, factor, csv_name, meta_name, printed, pdf in self.FIGURES:
            rows = read_csv(DATA / csv_name)
            meta = json.loads((DATA / meta_name).read_text(encoding="utf-8"))
            x_anchors = meta["axis_calibration"]["x"]["anchors_crop_px"]
            y_anchors = meta["axis_calibration"]["y"]["anchors_crop_px"]
            for row in rows:
                n = float(row["N_cycles"])
                k = float(row[factor])
                px = float(row["pixel_x_fixed_crop"])
                py = float(row["pixel_y_fixed_crop"])
                self.assertAlmostEqual(
                    interpolate_pixel_to_axis(px, x_anchors, log=True), n,
                    delta=max(1.0, n * 0.00002),
                )
                self.assertAlmostEqual(
                    interpolate_pixel_to_axis(py, y_anchors), k, delta=0.0001
                )

    def test_recorded_line_fits_reproduce_all_sample_pixel_y_values(self):
        for figure, factor, csv_name, meta_name, printed, pdf in self.FIGURES:
            rows = read_csv(DATA / csv_name)
            meta = json.loads((DATA / meta_name).read_text(encoding="utf-8"))
            fits = meta["curve_fits"]
            for row in rows:
                fit = fits[row["curve_group"]]
                expected = (
                    fit["slope_px_per_px"] * float(row["pixel_x_fixed_crop"])
                    + fit["intercept_crop_px"]
                )
                self.assertAlmostEqual(
                    float(row["pixel_y_fixed_crop"]), expected, delta=0.02
                )
                self.assertGreater(float(row["centerline_fit_RMS_px"]), 0)

    def test_each_group_is_monotonic_between_n0_and_nc(self):
        for figure, factor, csv_name, meta_name, printed, pdf in self.FIGURES:
            rows = read_csv(DATA / csv_name)
            meta = json.loads((DATA / meta_name).read_text(encoding="utf-8"))
            for group in ("1", "2", "3", "4"):
                curve = sorted(
                    (row for row in rows if row["curve_group"] == group),
                    key=lambda row: int(row["sample_index"]),
                )
                self.assertEqual(len(curve), 7)
                cycles = [float(row["N_cycles"]) for row in curve]
                factors = [float(row[factor]) for row in curve]
                self.assertTrue(all(a < b for a, b in zip(cycles, cycles[1:])))
                self.assertTrue(all(a > b for a, b in zip(factors, factors[1:])))
                fit = meta["curve_fits"][group]
                self.assertAlmostEqual(cycles[0], fit["N0_cycles"], delta=fit["N0_cycles"] * 1e-6)
                self.assertAlmostEqual(cycles[-1], fit["Nc_cycles"], delta=fit["Nc_cycles"] * 1e-6)

    def test_axis_scale_metadata_matches_source_chart_axes(self):
        for figure, factor, csv_name, meta_name, printed, pdf in self.FIGURES:
            meta = json.loads((DATA / meta_name).read_text(encoding="utf-8"))
            self.assertEqual(meta["axis_calibration"]["x"]["scale"], "log10")
            self.assertEqual(meta["axis_calibration"]["y"]["scale"], "linear")
            x_anchors = meta["axis_calibration"]["x"]["anchors_crop_px"]
            decades = [
                math.log10(x_anchors[i + 1][0]) - math.log10(x_anchors[i][0])
                for i in range(len(x_anchors) - 1)
            ]
            self.assertTrue(all(abs(value - 1.0) < 1e-9 for value in decades))

    def test_uncertainties_and_source_hashes_are_present(self):
        for figure, factor, csv_name, meta_name, printed, pdf in self.FIGURES:
            rows = read_csv(DATA / csv_name)
            meta = json.loads((DATA / meta_name).read_text(encoding="utf-8"))
            self.assertEqual(len(meta["source_pdf_sha256"]), 64)
            self.assertEqual(len(meta["page_raster"]["sha256"]), 64)
            self.assertEqual(len(meta["crop"]["sha256"]), 64)
            for row in rows:
                self.assertGreater(float(row["N_uncertainty_cycles"]), 0)
                self.assertGreater(float(row["K_factor_uncertainty"]), 0)
                self.assertEqual(row["pixel_half_width_assumption"], "1.5")


if __name__ == "__main__":
    unittest.main()
