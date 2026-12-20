"""Regression of the 2026-12-20 source-label and full-raster corrections."""
import csv
import json
import math
import unittest
from dataclasses import replace
from pathlib import Path

from mechcalc.machine_elements.spur_gear_strength import (
    SpurGearFatigueChartDatum,
    calculate_spur_gear_allowable_fatigue_stress_from_chart_data,
)

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "07-Mechanical-Knowledge" / "03-公式数据库"


def read(name):
    with (DATA / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def interp(x, pairs, log=False):
    for (p0, v0), (p1, v1) in zip(pairs, pairs[1:]):
        if p0 <= x <= p1:
            v = v0 + (x-p0)*(v1-v0)/(p1-p0)
            return 10**v if log else v
    raise ValueError("outside axis")


def datum(figure, value, status, printed, pdf, abscissa, scale):
    return SpurGearFatigueChartDatum(
        value=value, figure_id=figure, material_key="review_fixture",
        hardness_value=200, hardness_scale="HBW", quality_grade="MQ",
        source_id="BK-MD11-1to4", printed_page=printed, pdf_page=pdf,
        verification_status=status,
        approval_reference="SYNTHETIC_TEST_ONLY" if status == "approved_design_release" else "",
        chart_abscissa_value=abscissa, chart_abscissa_quantity=scale,
        material_condition_key="synthetic_fixture_only", curve_id="fixture",
    )


class Chapter10SourceCorrectionTests(unittest.TestCase):
    def test_corrected_group_identity_and_shared_endpoint(self):
        rows = read("齿轮图10-18_10-19原图组号端点复核_v2.csv")
        self.assertEqual(len(rows), 16)
        k = {(r["figure_id"], r["curve_group"], r["anchor_type"]): float(r["N_cycles_estimate"]) for r in rows}
        self.assertEqual(len(k), 16)
        self.assertEqual(k["图10-18", "1", "N0"], 10000)
        self.assertEqual(k["图10-18", "2", "N0"], 1000)
        self.assertGreater(k["图10-19", "1", "N0"], k["图10-19", "2", "N0"])
        self.assertGreater(k["图10-19", "1", "Nc"], k["图10-19", "2", "Nc"])
        self.assertEqual(k["图10-19", "3", "Nc"], k["图10-19", "4", "Nc"])
        # v2 remains historical evidence; current Nc values come from v3 trace endpoints.
        v3 = read("齿轮图10-18_10-19原图组号端点复核_v3.csv")
        self.assertEqual(len(v3), 16)
        traces = {
            "图10-18": read("齿轮图10-18_KFN原图中心线追踪_v3_估读.csv"),
            "图10-19": read("齿轮图10-19_KHN原图中心线追踪_v3_估读.csv"),
        }
        for endpoint in v3:
            points = [row for row in traces[endpoint["figure_id"]]
                      if row["curve_group"] == endpoint["curve_group"]]
            points.sort(key=lambda row: int(row["point_index"]))
            point = points[0] if endpoint["anchor_type"] == "N0" else points[-1]
            factor_key = "K_FN_estimate" if endpoint["figure_id"] == "图10-18" else "K_HN_estimate"
            uncertainty_key = "K_FN_uncertainty_estimate" if endpoint["figure_id"] == "图10-18" else "K_HN_uncertainty_estimate"
            self.assertAlmostEqual(float(endpoint["N_cycles_estimate"]), float(point["N_cycles_estimate"]), places=5)
            self.assertAlmostEqual(float(endpoint["K_at_printed_level"]), float(point[factor_key]), places=6)
            self.assertEqual(float(endpoint["pixel_x"]), float(point["pixel_x_crop"]))
            self.assertEqual(float(endpoint["pixel_y"]), float(point["pixel_y_crop"]))
            self.assertAlmostEqual(float(endpoint["K_uncertainty_estimate"]), float(point[uncertainty_key]), places=6)
            self.assertEqual(endpoint["source_crop_sha256"], point["source_crop_sha256"])
            self.assertEqual(endpoint["verification_status"], "source_trace_endpoint_estimate_not_design_release")

    def test_endpoint_coordinates_reproduce_cycles_and_remain_estimates(self):
        meta = json.loads((DATA / "齿轮图10-18_10-19原图组号端点复核_v2.json").read_text(encoding="utf-8"))
        for r in read("齿轮图10-18_10-19原图组号端点复核_v2.csv"):
            f = meta["figures"][r["figure_id"]]
            actual = interp(float(r["pixel_x"]), f["x_log10_tick_pixel_anchors"], log=True)
            self.assertAlmostEqual(float(r["N_cycles_estimate"]), actual, delta=actual*0.006)
            self.assertEqual(f["crop_sha256"], r["source_crop_sha256"])
            self.assertIn("not_design_release", r["verification_status"])

    def test_all_six_previous_life_chart_datasets_are_quarantined(self):
        for fig, factor in [(18, "KFN"), (19, "KHN")]:
            for suffix in ["曲线锚点估读.csv", "曲线分段采样估读.csv", "独立中心线追踪估读_v1.csv"]:
                self.assertEqual({r["verification_status"] for r in read(f"齿轮图10-{fig}_{factor}{suffix}")},
                                 {"superseded_wrong_group_or_endpoint_not_design_release"})

    def test_1013_full_size_axis_and_order(self):
        meta = json.loads((DATA / "齿轮图10-13_原尺寸中心线复核_v3_方法与标定.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["crop_size_px"], [1800, 2100])
        self.assertEqual(meta["x_pixel_value_anchors"][0], [164, 1.03])
        self.assertEqual(meta["x_pixel_value_anchors"][3], [587, 1.08])
        rows = read("齿轮图10-13_KFbeta_KHbeta原尺寸中心线复核_v3.csv")
        self.assertEqual(len(rows), 67)
        self.assertEqual(meta["samples"], len(rows))
        for row in rows:
            x, y = float(row["pixel_x_full_crop"]), float(row["pixel_y_full_crop"])
            self.assertAlmostEqual(y, (float(row["ink_y_low"])+float(row["ink_y_high"]))/2)
            self.assertAlmostEqual(float(row["KFbeta"]), interp(x, meta["x_pixel_value_anchors"]), delta=0.00000051)
            self.assertAlmostEqual(float(row["KHbeta_estimate"]), interp(y, meta["y_pixel_value_anchors"]), delta=0.00000051)
            self.assertGreater(float(row["KFbeta_reading_halfwidth"]), 0)
            self.assertGreater(float(row["KHbeta_reading_halfwidth"]), 0)
            self.assertIn("not_design_release", row["verification_status"])
        for x in {r["pixel_x_full_crop"] for r in rows}:
            values = [float(r["KHbeta_estimate"]) for r in rows if r["pixel_x_full_crop"] == x]
            self.assertEqual(values, sorted(set(values)))

    def test_1021a_six_material_quality_branches(self):
        rows = read("齿轮图10-21_a_铸铁六分支源图候选点_v1.csv")
        meta = json.loads((DATA / "齿轮图10-21_a_铸铁六分支方法_v1.json").read_text(encoding="utf-8"))
        self.assertEqual(len(rows), 28)
        self.assertEqual(meta["actual_sample_count"], len(rows))
        self.assertEqual({(r["material"],r["quality_grade"]) for r in rows},
                         {(m,g) for m in ("球墨铸铁","可锻铸铁","灰铸铁") for g in ("ME","ML=MQ")})
        for r in rows:
            self.assertAlmostEqual(float(r["hardness_HBW"]), interp(float(r["pixel_x_page"]),meta["x_HBW_anchors_page_px"]), places=3)
            self.assertAlmostEqual(float(r["sigma_Hlim_MPa"]), interp(float(r["pixel_y_page"]),meta["y_MPa_anchors_page_px"]), places=3)
            self.assertIn("not_design_release", r["verification_status"])

    def test_real_source_candidate_and_legacy_status_cannot_enter_allowable_stress(self):
        # Real stored statuses are carried through Eq.10-14's gate; no actual datum is promoted.
        life = next(r for r in read("齿轮图10-18_10-19原图组号端点复核_v2.csv") if r["figure_id"] == "图10-19")
        candidate = read("齿轮图10-21_a_铸铁六分支源图候选点_v1.csv")[0]
        l = datum("图10-19", float(life["K_at_printed_level"]), life["verification_status"], 219, 222,float(life["N_cycles_estimate"]),"N_cycles")
        lim = datum("图10-21",float(candidate["sigma_Hlim_MPa"]),candidate["verification_status"],221,224,200,"HBW")
        with self.assertRaisesRegex(ValueError,"not approved"):
            calculate_spur_gear_allowable_fatigue_stress_from_chart_data(lim,l,1,stress_mode="contact",quality_grade="MQ")
        reviewed_fixture = replace(lim,verification_status="approved_design_release",approval_reference="SYNTHETIC_TEST_ONLY")
        with self.assertRaisesRegex(ValueError,"not approved"):
            calculate_spur_gear_allowable_fatigue_stress_from_chart_data(reviewed_fixture,l,1,stress_mode="contact",quality_grade="MQ")
        legacy = replace(l,verification_status="superseded_wrong_group_or_endpoint_not_design_release")
        with self.assertRaisesRegex(ValueError,"not approved"):
            calculate_spur_gear_allowable_fatigue_stress_from_chart_data(reviewed_fixture,legacy,1,stress_mode="contact",quality_grade="MQ")

    def test_registered_pages_and_uncertainty_are_enforced(self):
        lim = datum("图10-21",600,"approved_design_release",221,224,200,"HBW")
        life = datum("图10-19",0.9,"approved_design_release",219,222,1e6,"N_cycles")
        result=calculate_spur_gear_allowable_fatigue_stress_from_chart_data(lim,life,1,stress_mode="contact",quality_grade="MQ")
        self.assertAlmostEqual(result.allowable_stress.allowable_stress_mpa,540)
        for bad in (replace(lim, printed_page=220),replace(lim,pdf_page=225)):
            with self.assertRaisesRegex(ValueError,"page pair"):
                calculate_spur_gear_allowable_fatigue_stress_from_chart_data(bad,life,1,stress_mode="contact",quality_grade="MQ")
        for u in [float("nan"),float("inf"),-1.0]:
            with self.assertRaisesRegex(ValueError,"value_uncertainty"):
                calculate_spur_gear_allowable_fatigue_stress_from_chart_data(replace(lim,value_uncertainty=u),life,1,stress_mode="contact",quality_grade="MQ")
