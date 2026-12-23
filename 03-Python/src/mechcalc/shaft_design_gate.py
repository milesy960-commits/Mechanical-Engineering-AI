"""Calculation and provenance gate for a nominal, solid stepped shaft."""
import argparse
from dataclasses import asdict
import json
import math
from pathlib import Path

from mechcalc.machine_elements.parallel_keys import calculate_parallel_key_working_length
from mechcalc.machine_elements.shaft_cad_parameters import build_shaft_cad_parameter_payload, shaft_cad_payload_to_dict
from mechcalc.machine_elements.shaft_geometry import ShaftGeometrySegment, create_stepped_shaft_geometry
from mechcalc.machine_elements.shaft_preliminary_sizing import calculate_preliminary_shaft_diameter
from mechcalc.machine_elements.shaft_statics import (
    AppliedBendingCouple, TransversePointLoad, calculate_simply_supported_shaft,
)
from mechcalc.machine_elements.shaft_strength import (
    calculate_textbook_shaft_equivalent_stress,
    evaluate_textbook_shaft_bending_strength,
)

BOOK = "濮良贵等《机械设计》第十一版"
EXCLUSIONS = ["疲劳", "刚度", "临界转速", "轴承寿命", "局部应力集中"]


def fields(value, path, names):
    if not isinstance(value, dict):
        raise ValueError(f"{path}: object required")
    unknown = value.keys() - set(names.split())
    if unknown:
        raise ValueError(f"{path}: unknown fields {sorted(unknown)}")


def validate_fields(data):
    fields(data, "input", "material drive torque statics segments")
    fields(data["material"], "material", "grade heat_treatment blank_diameter_mm basis")
    fields(data["drive"], "drive", "material_group power_kw speed_rpm coefficient_a0 coefficient_basis")
    fields(data["torque"], "torque", "nature alpha alpha_basis magnitude_nm magnitude_basis")
    if data.get("statics") is not None:
        setup = data["statics"]
        fields(setup, "statics", "support_x_mm point_loads applied_couples")
        for row in setup.get("point_loads", []):
            fields(row, "point_load", "x_mm force_y_n force_z_n")
        for row in setup.get("applied_couples", []):
            fields(row, "applied_couple", "x_mm moment_y_nm moment_z_nm")
    for segment in data["segments"]:
        fields(segment, "segment", "id diameter_mm length_mm interval_x_mm interval_basis "
               "moment_basis bending_moment_nm keyway_count keyway_allowance_percent keyway_basis keyway")
        if "keyway" in segment:
            fields(segment["keyway"], "keyway", "form width_mm height_mm depth_mm length_mm allowable_mpa basis")
        if data.get("statics") is not None and ("moment_basis" in segment or "bending_moment_nm" in segment):
            raise ValueError("section moment overrides are incompatible with statics")
        for key in ("diameter_mm", "length_mm"):
            if segment.get(key) is not None:
                fields(segment[key], f"segment.{key}", "value source basis")


def number(value, name, minimum=None):
    if type(value) not in (float, int) or not math.isfinite(value):
        raise ValueError(f"{name}: finite number required")
    if minimum is not None and value < minimum:
        raise ValueError(f"{name}: must be >= {minimum}")
    return value


def basis(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name}: explicit basis required")
    return value.strip()


def dimension(segment, field, missing):
    entry = segment.get(field)
    if entry is None or entry.get("value") is None or not entry.get("basis"):
        missing.append(f"{segment['id']}.{field}: value and dimension source required")
        return None
    value = number(entry["value"], field)
    if value <= 0 or entry.get("source") not in ("calculation", "structure_rule", "user"):
        raise ValueError(f"{field}: positive value and valid source category required")
    return {"value": value, "source": entry["source"], "basis": basis(entry["basis"], field)}


def load_model(data):
    setup = data.get("statics")
    if setup is None:
        return None, None, []
    a, b = (number(value, "support_x_mm") for value in setup["support_x_mm"])
    loads = [
        TransversePointLoad((number(row["x_mm"], "load.x_mm") - a) / 1000,
                            number(row["force_y_n"], "force_y_n"),
                            number(row["force_z_n"], "force_z_n"))
        for row in setup.get("point_loads", [])
    ]
    couples = [
        AppliedBendingCouple((number(row["x_mm"], "couple.x_mm") - a) / 1000,
                             number(row["moment_y_nm"], "moment_y_nm"),
                             number(row["moment_z_nm"], "moment_z_nm"))
        for row in setup.get("applied_couples", [])
    ]
    statics = calculate_simply_supported_shaft((b - a) / 1000, loads, applied_couples=couples)
    stations = sorted({0.0, statics.span_m, *(load.x_m for load in loads), *(c.x_m for c in couples)})
    return a, statics, stations


def section_moment(segment, support, statics, stations, missing):
    if statics is None:
        basis(segment["moment_basis"], "moment_basis")
        return number(segment["bending_moment_nm"], "bending_moment_nm", 0)
    interval = segment.get("interval_x_mm")
    if interval is None or not segment.get("interval_basis"):
        missing.append(f"{segment['id']}.interval_x_mm: axial station bounds and source required")
        return None
    basis(segment["interval_basis"], "interval_basis")
    lo, hi = ((number(value, "interval_x_mm") - support) / 1000 for value in interval)
    if lo >= hi:
        raise ValueError("segment interval must increase")
    # Outside all supports and applied loads the free tail has zero bending.
    points = [(lo, "right"), (hi, "left")]
    points += [(x, side) for x in stations if lo < x < hi for side in ("left", "right")]
    return max(statics.moment_at(x, side).resultant_moment_nm
               if statics.min_x_m <= x <= statics.max_x_m else 0.0 for x, side in points)


def check_keyway(keyway, diameter_mm, segment_length_mm, moment_nm, torque_nm, alpha, shaft_allowable_mpa):
    """Check key bearing pressure and nominal shaft stress with reduced W."""
    provenance = basis(keyway["basis"], "keyway.basis")
    form = keyway["form"]
    if form not in ("A", "C"):
        raise ValueError("keyway.form: expected A or C")
    width, height, depth, length, allowable = (
        number(keyway[field], f"keyway.{field}", 0)
        for field in ("width_mm", "height_mm", "depth_mm", "length_mm", "allowable_mpa")
    )
    effective_length = calculate_parallel_key_working_length(form, length, width)
    if not (0 < width <= length <= segment_length_mm and 0 < depth < height
            and depth < diameter_mm and width < diameter_mm and effective_length > 0 and allowable > 0):
        raise ValueError("invalid key or keyway geometry or allowable pressure")
    gross_w = math.pi * diameter_mm**3 / 32
    net_w = gross_w - width * depth * (diameter_mm - depth)**2 / (2 * diameter_mm)
    if net_w <= 0:
        raise ValueError("keyway leaves no positive bending section modulus")
    pressure = 4000 * torque_nm / (height * effective_length * diameter_mm)
    equivalent = 1000 * math.hypot(moment_nm, alpha * torque_nm) / net_w
    return {
        "basis": provenance, "effective_length_mm": effective_length,
        "gross_w_mm3": gross_w, "net_w_mm3": net_w,
        "bearing_pressure_mpa": pressure, "bearing_allowable_mpa": allowable,
        "equivalent_stress_mpa": equivalent, "shaft_allowable_mpa": shaft_allowable_mpa,
        "bearing_passes": pressure <= allowable, "shaft_passes": equivalent <= shaft_allowable_mpa,
    }


def calculate(data):
    validate_fields(data)
    material = data["material"]
    basis(material["basis"], "material.basis")
    drive = data["drive"]
    basis(drive["coefficient_basis"], "coefficient_basis")
    number(drive["power_kw"], "power_kw")
    number(drive["speed_rpm"], "speed_rpm")
    number(drive["coefficient_a0"], "coefficient_a0")
    torque = data["torque"]
    alpha = number(torque["alpha"], "alpha")
    basis(torque["alpha_basis"], "alpha_basis")
    basis(torque["magnitude_basis"], "magnitude_basis")
    magnitude = number(torque["magnitude_nm"], "magnitude_nm", 0)
    if alpha != calculate_textbook_shaft_equivalent_stress(1.0, 0.0, magnitude, torque["nature"]).alpha:
        raise ValueError("specified alpha disagrees with the textbook torque nature")
    blank = number(material["blank_diameter_mm"], "blank_diameter_mm", 0)
    support, statics, stations = load_model(data)
    missing, failures, rows = [], [], []
    identifiers = [basis(segment["id"], "segment.id") for segment in data["segments"]]
    if not identifiers or len(set(identifiers)) != len(identifiers):
        raise ValueError("provide at least one segment with a unique id")
    if statics is None:
        missing.append("statics: support locations and signed transverse loads needed for complete shaft design")
    keyed = False
    for segment in data["segments"]:
        name = segment["id"]
        diameter = dimension(segment, "diameter_mm", missing)
        length = dimension(segment, "length_mm", missing)
        keyways = segment["keyway_count"]
        allowance = number(segment["keyway_allowance_percent"], "keyway_allowance_percent", 0)
        if type(keyways) is not int:
            raise ValueError("keyway_count must be an integer")
        if "keyway" in segment and keyways != 1:
            raise ValueError("detailed keyway check requires exactly one keyway")
        if keyways:
            keyed = True
            basis(segment["keyway_basis"], "keyway_basis")
        sizing = calculate_preliminary_shaft_diameter(
            drive["material_group"], None, drive["power_kw"], drive["speed_rpm"],
            coefficient_a0=drive["coefficient_a0"], keyway_count=keyways,
            keyway_allowance_percent=allowance)
        moment = section_moment(segment, support, statics, stations, missing)
        row = {"id": name, "diameter_mm": diameter, "length_mm": length,
               "interval_x_mm": segment.get("interval_x_mm"), "interval_basis": segment.get("interval_basis"),
               "moment_basis": segment.get("moment_basis"), "M_nm": moment, "T_nm": magnitude, "torsion": asdict(sizing),
               "torsion_source": f"{BOOK}，表15-3 印刷页386；键槽放大 印刷页387（PDF页390）",
               "keyway_selection_basis": segment.get("keyway_basis"),
               "section_modulus_basis": "完整实心圆截面名义 W、WT，未扣除键槽",
               "bending_source": f"{BOOK}，表15-1 印刷页378–379；式15-5 印刷页388–389"}
        if statics and length and segment.get("interval_x_mm"):
            x1, x2 = segment["interval_x_mm"]
            if not math.isclose(x2 - x1, length["value"], rel_tol=0, abs_tol=1e-8):
                raise ValueError(f"{name}: length disagrees with axial interval")
        if diameter:
            d = diameter["value"]
            if d > blank:
                raise ValueError(f"{name}: diameter exceeds blank diameter")
            if d < sizing.adjusted_minimum_diameter_mm:
                failures.append({"segment": name, "check": "torsion_minimum_diameter"})
        if diameter and moment is not None:
            result = evaluate_textbook_shaft_bending_strength(
                d / 1000, moment, magnitude, torque["nature"], material["grade"],
                material["heat_treatment"], blank_diameter_mm=blank)
            stress = result.equivalent_stress
            row["bending"] = {"passes": result.passes, "stress_mpa": stress.equivalent_stress_pa / 1e6,
                              "allowable_mpa": result.allowable_stress.allowable_bending_stress_mpa,
                              "alpha": stress.alpha, "section_moduli_and_stress": asdict(stress),
                              "allowable_source": asdict(result.allowable_stress)}
            if not result.passes:
                failures.append({"segment": name, "check": "nominal_bending_torsion"})
            if "keyway" in segment and length:
                reduced = check_keyway(
                    segment["keyway"], d, length["value"], moment, magnitude, alpha,
                    row["bending"]["allowable_mpa"],
                )
                row["keyway_check"] = reduced
                if not reduced["bearing_passes"]:
                    failures.append({"segment": name, "check": "key_bearing_pressure"})
                if not reduced["shaft_passes"]:
                    failures.append({"segment": name, "check": "keyway_bending_torsion"})
        rows.append(row)
    for left, right in zip(rows, rows[1:]):
        if left["interval_x_mm"] and right["interval_x_mm"] and not math.isclose(
            left["interval_x_mm"][1], right["interval_x_mm"][0], rel_tol=0, abs_tol=1e-8
        ):
            raise ValueError("segment intervals must be ordered and contiguous")
    if statics and all(row["interval_x_mm"] for row in rows):
        ends = (support + 1000 * statics.min_x_m, support + 1000 * statics.max_x_m)
        if rows[0]["interval_x_mm"][0] > ends[0] + 1e-8 or rows[-1]["interval_x_mm"][1] < ends[1] - 1e-8:
            raise ValueError("segments must cover all modeled supports and loads")
    status = "rejected" if failures else ("structure_pending" if missing else "calculation_passed")
    samples = [
        dict(asdict(statics.moment_at(x, side)), x_mm=support + 1000 * x, side=side)
        for x in stations for side in ("left", "right")
    ] if statics else []
    return {"moment_samples": samples, "status": status, "cad_called": False, "material": material, "drive": drive,
            "torque": torque, "reactions": asdict(statics.reactions) if statics else None,
            "dimensions": rows, "missing": missing, "failures": failures,
            "not_checked": EXCLUSIONS,
            "required_drawing_notice": "键槽未建模，不用于制造" if keyed else "流程验证，不用于制造"}


def cad_payload(result):
    if result["status"] != "calculation_passed":
        raise ValueError("CAD JSON requires a passed calculation and complete dimension sources")
    geometry = create_stepped_shaft_geometry([
        ShaftGeometrySegment(row["interval_x_mm"][0] / 1000,
                             row["interval_x_mm"][1] / 1000,
                             row["diameter_mm"]["value"] / 1000)
        for row in result["dimensions"]
    ])
    return shaft_cad_payload_to_dict(build_shaft_cad_parameter_payload(geometry))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--cad-json", type=Path, help="write a new CAD contract only when the gate passes")
    args = parser.parse_args()
    try:
        data = json.loads(args.input.read_text(encoding="utf-8-sig"))
        result = calculate(data)
        if args.cad_json is not None and result["status"] == "calculation_passed":
            payload = cad_payload(result)
            with args.cad_json.open("x", encoding="utf-8") as output:
                json.dump(payload, output, indent=2, allow_nan=False)
                output.write("\n")
    except (AttributeError, KeyError, TypeError, ValueError, OSError) as exc:
        result = {"status": "invalid_input", "cad_called": False, "error": str(exc)}
    print(json.dumps(result, ensure_ascii=True, indent=2, allow_nan=False))
    return {"calculation_passed": 0, "rejected": 2, "structure_pending": 3, "invalid_input": 4}[result["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
