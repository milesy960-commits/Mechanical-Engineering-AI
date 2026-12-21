"""Independent recomputation of explicitly scoped design claims.

No submitted result is used as an operand for deterministic calculations.
For key sizing, the submitted section/length are the candidate geometry,
not the independently calculated required length or pressure.
"""
from math import isfinite

from mechcalc.machine_elements.parallel_keys import (
    calculate_parallel_key_strength_check,
    select_key_allowable_pressure_range,
    select_parallel_key_size,
)
from mechcalc.transmission.powertrain import shaft_state_from_power_speed, transmit_through_stage
from mechcalc.transmission.verification_geometry import (
    gear_ratio, positive, shaft_power_from_torque_speed, shaft_speed_from_power_torque,
    standard_spur_center_distance, transmission_ratio,
)
from mechcalc.verification_config import DEFAULT_RELATIVE_TOLERANCE_PERCENT, TOLERANCE_SOURCE

POWER_SOURCE = "冯立艳、李建功《机械设计课程设计》第6版，p.16–17/PDF30–31，式(2-11)～(2-13)"
RATIO_SOURCE = "冯立艳、李建功《机械设计课程设计》第6版，p.14/PDF28，式(2-6)"
GEAR_SOURCE = "濮良贵等《机械设计》第十一版，例题10-1，p.222、226/PDF225、229"
KEY_SOURCE = "濮良贵等《机械设计》第十一版，p.115–118/PDF119–122，式(6-1)、表6-1、表6-2、例题6-1"


def _finite(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value):
        raise ValueError(f"{name}: expected finite number")
    return value


def _fields(mapping, required):
    if not isinstance(mapping, dict):
        raise ValueError("expected JSON object")
    if set(mapping) != set(required):
        raise ValueError(f"missing fields: {sorted(set(required)-set(mapping))}; unexpected fields: {sorted(set(mapping)-set(required))}")


def _row(item, field, status, **details):
    return {"id": item, "field": field, "status": status, **details}


_SCOPES = {
    "shaft_torsion_min_diameter": "扭转初估；按输入键槽数量作经验增量；不覆盖弯扭、应力集中、疲劳、轴向载荷、变载荷及刚度。",
    "shaft_bending_torsion": "对称弯曲、指定扭转载荷循环的实心圆轴名义截面；不扣键槽、不计应力集中、轴向应力、变载荷谱、精确疲劳及刚度。",
    "rolling_bearing_life": "恒载恒速、普通温度、90%可靠度的基本额定寿命；输入为轴承/支点实际总径向及轴向载荷；不核算支承反力、派生轴向力、变载荷、静强度、限速、润滑、预紧、配合及其他失效。",
}


def _basis(value):
    if (not isinstance(value, str) or not value.strip() or value.strip().lower() in ("unknown", "n/a", "?", "未知")
            or any(token in value.lower() for token in ("待核验", "未验证", "unverified", "not verified", "unknown source"))):
        raise ValueError("documented source and selection rationale required")
    return value


def _minimum(item, field, submitted, required, unit, source, **details):
    submitted = positive(submitted, field)
    required = positive(required, "minimum_required")
    passes = submitted >= required
    return _row(item, field, "满足" if passes else "不满足", submitted=submitted,
                minimum_required=required, unit=unit, margin_percent=_finite((submitted/required-1)*100, "margin_percent"),
                safety_risk=not passes, source=source, **details)


def _has_estimate(value):
    if isinstance(value, dict):
        return any(_has_estimate(v) for v in value.values())
    if isinstance(value, list):
        return any(_has_estimate(v) for v in value)
    return isinstance(value, str) and any(x in value.lower() for x in ("估读", "estimate_only", "estimate-only", "not-design-release"))


def _compare(item, field, submitted, calculated, tolerance, source):
    _finite(submitted, field)
    positive(calculated, field)
    difference = _finite((submitted - calculated) / calculated * 100, "difference_percent")
    return _row(item, field, "一致" if submitted > 0 and abs(difference) <= tolerance else "不一致",
                submitted=submitted, calculated=calculated, difference_percent=difference,
                tolerance_percent=tolerance, source=source)


def _key(item, inputs, submitted):
    _fields(inputs, ("torque_nm", "shaft_diameter_mm", "hub_length_mm", "connection",
                     "key_type", "layout", "weakest_material", "load_condition",
                     "allowable_pressure_mpa", "allowable_basis"))
    _fields(submitted, ("width_b_mm", "height_h_mm", "nominal_length_mm"))
    if inputs["connection"] != "static_parallel_key":
        raise ValueError("only static ordinary parallel-key connections supported")
    factors = {"single": 1.0, "two_opposed_180": 1.5}
    factor = factors.get(inputs["layout"])
    if factor is None:
        raise ValueError("unsupported key layout; no automatic load-sharing assumption")
    torque = positive(inputs["torque_nm"], "torque_nm")
    d = positive(inputs["shaft_diameter_mm"], "shaft_diameter_mm")
    hub = positive(inputs["hub_length_mm"], "hub_length_mm")
    b, h, length = (positive(submitted[k], k) for k in ("width_b_mm", "height_h_mm", "nominal_length_mm"))
    size = select_parallel_key_size(d)
    if (b, h) != (size.width_b_mm, size.height_h_mm):
        raise ValueError("nonstandard section for shaft diameter; applicability of this strength check not established")
    material = {"forged_steel": "steel", "cast_iron": "cast_iron"}.get(inputs["weakest_material"])
    if material is None:
        raise ValueError("weakest material must match Table 6-2 (forged_steel/cast_iron)")
    allowed = select_key_allowable_pressure_range(material, inputs["load_condition"])
    limit = positive(inputs["allowable_pressure_mpa"], "allowable_pressure_mpa")
    if not isinstance(inputs["allowable_basis"], str) or not inputs["allowable_basis"].strip():
        raise ValueError("allowable pressure selection basis required")
    if not allowed.minimum_mpa <= limit <= allowed.maximum_mpa:
        raise ValueError("allowable pressure outside applicable Table 6-2 range")
    # Opposed identical double keys: effective length is 1.5 times single-key
    # working length (MD11 p.117–118), equivalently divide total torque by 1.5.
    check = calculate_parallel_key_strength_check(torque / factor, d, b, h, length,
                                                 inputs["key_type"], limit)
    working = check.working_length_mm
    required_working = positive(working * check.compressive_stress_mpa / limit, "required_working_length")
    required_nominal = required_working + (length - working)
    margin = _finite((length / required_nominal - 1) * 100, "margin_percent")
    # No numerical comparison tolerance may turn insufficient strength into a pass.
    strength = "满足" if check.compressive_passes else "不满足"
    details = dict(submitted=length, minimum_required=required_nominal, unit="mm",
                   margin_percent=margin, working_length_mm=working,
                   required_working_length_mm=required_working,
                   effective_working_length_mm=factor * working,
                   compressive_stress_mpa=check.compressive_stress_mpa,
                   allowable_pressure_mpa=limit, load_sharing_factor=factor,
                   allowable_basis=inputs["allowable_basis"], source=KEY_SOURCE,
                   safety_risk=not check.compressive_passes,
                   scope="普通平键静连接挤压强度；未校核轴、轮毂、键槽、剪切或配合")
    rows = [_row(item, "nominal_length_mm (挤压强度)", strength, **details)]
    # A long key is not a strength error solely for being longer than minimum.
    # Separate physical applicability gate: hub/table bounds and p.117 guidance.
    if length > hub or not size.key_length_min_mm <= length <= size.key_length_max_mm:
        rows.append(_row(item, "key_geometry", "不满足", reason="键长超过轮毂或超出表6-1范围",
                         submitted=length, maximum=min(hub, size.key_length_max_mm), source=KEY_SOURCE))
    elif length > 1.8 * d:
        rows.append(_row(item, "key_geometry", "无法核验", reason="键长超过 p.117 一般建议上限 1.8d，需另核载荷分布",
                         source=KEY_SOURCE))
    return rows


def _evaluate(item, tolerance):
    fields = ("id", "kind", "inputs", "submitted", "input_source")
    _fields(item, fields + ("source_quality",) if "source_quality" in item else fields)
    if not isinstance(item["input_source"], str) or not item["input_source"].strip():
        raise ValueError("input_source required")
    name, kind, inputs, submitted = (item[k] for k in ("id", "kind", "inputs", "submitted"))
    if _has_estimate(item):
        return [_row(name, kind, "无法核验", source_quality="估读值", reason="估读值或非放行依据不得用于整体通过")]
    if not isinstance(kind, str):
        raise ValueError("kind must be a string")
    if kind in _SCOPES or "source_quality" in item:
        _basis(item["input_source"])
        if item.get("source_quality") != "verified":
            raise ValueError("source_quality must be verified; estimate_only is not accepted for pass")
    if kind in ("shaft_torsion_min_diameter", "shaft_bending_torsion"):
        from mechcalc.verification_shaft import torsion, bending
        return (torsion if kind == "shaft_torsion_min_diameter" else bending)(name, inputs, submitted)
    if kind == "rolling_bearing_life":
        from mechcalc.verification_bearing import bearing_life
        return bearing_life(name, inputs, submitted)
    if kind == "parallel_key":
        return _key(name, inputs, submitted)
    operations = {
        "shaft_torque": (("power_kw", "speed_rpm"), "torque_nm",
                         lambda **kw: shaft_state_from_power_speed(**kw).torque_nm, POWER_SOURCE),
        "shaft_power": (("torque_nm", "speed_rpm"), "power_kw", shaft_power_from_torque_speed, POWER_SOURCE),
        "shaft_speed": (("power_kw", "torque_nm"), "speed_rpm", shaft_speed_from_power_torque, POWER_SOURCE),
        "speed_ratio": (("input_speed_rpm", "output_speed_rpm"), "ratio", transmission_ratio, RATIO_SOURCE),
        "gear_ratio": (("pinion_teeth", "gear_teeth"), "ratio", gear_ratio, GEAR_SOURCE),
        "spur_center_distance": (("geometry", "module_mm", "pinion_teeth", "gear_teeth"), "center_distance_mm",
                                 standard_spur_center_distance, GEAR_SOURCE),
    }
    if kind == "stage":
        _fields(inputs, ("power_kw", "speed_rpm", "ratio", "efficiency"))
        values = {k: positive(v, k) for k, v in inputs.items()}
        state = shaft_state_from_power_speed(values["power_kw"], values["speed_rpm"])
        out = transmit_through_stage(state, values["ratio"], values["efficiency"]).output_state
        fields = ("power_kw", "speed_rpm", "torque_nm")
        if not isinstance(submitted, dict) or set(submitted) - set(fields):
            raise ValueError("stage submitted must contain only power_kw, speed_rpm, torque_nm")
        rows = []
        for field in fields:
            try:
                rows.append(_compare(name, field, submitted.get(field), getattr(out, field), tolerance, POWER_SOURCE))
            except (ValueError, OverflowError) as exc:
                rows.append(_row(name, field, "无法核验", reason=str(exc)))
        return rows
    if kind not in operations:
        raise ValueError("unsupported kind")
    fields, field, function, source = operations[kind]
    _fields(inputs, fields)
    _fields(submitted, (field,))
    operands = dict(inputs)
    if kind == "spur_center_distance":
        if operands.pop("geometry") != "standard_external_spur":
            raise ValueError("only standard external spur gears without profile shift supported")
    for k, value in operands.items():
        positive(value, k)
    calculated = function(**operands)
    return [_compare(name, field, submitted[field], calculated, tolerance, source)]


def verify_design(document, *, tolerance_percent=DEFAULT_RELATIVE_TOLERANCE_PERCENT):
    """Return machine-readable report; any unresolved claim blocks overall pass."""
    tolerance = _finite(tolerance_percent, "tolerance_percent")
    if not 0 <= tolerance < 100:
        raise ValueError("tolerance_percent must satisfy 0 <= value < 100")
    _fields(document, ("checks", "planned_ids") if "planned_ids" in document else ("checks",))
    planned_ids = document.get("planned_ids")
    if "planned_ids" in document:
        if (not isinstance(planned_ids, list) or not planned_ids or
                not all(isinstance(v, str) and v.strip() and "::" not in v for v in planned_ids) or
                len(set(planned_ids)) != len(planned_ids)):
            raise ValueError("planned_ids must be a nonempty list of unique planned IDs")
    checks = document["checks"]
    if not isinstance(checks, list) or not checks:
        raise ValueError("checks must be a nonempty list")
    rows = []
    ids = set()
    for index, item in enumerate(checks):
        name = item.get("id") if isinstance(item, dict) else None
        if not isinstance(name, str) or not name.strip() or name in ids:
            rows.append(_row(f"checks[{index}]", "input", "无法核验", reason="missing or duplicate check id"))
            continue
        ids.add(name)
        start = len(rows)
        try:
            if planned_ids is not None and (name != f"{name.split('::', 1)[0]}::{item.get('kind')}" or
                                             name.split("::", 1)[0] not in planned_ids):
                raise ValueError("check id must be planned_id::kind and refer to a declared planned ID")
            result = _evaluate(item, tolerance)
            for row in result:
                row["input_source"] = item["input_source"]
                row["kind"] = item["kind"]
            if result:
                geom = {}
                for values in (item["inputs"], item["submitted"]):
                    for field, value in values.items():
                        if field.endswith("_mm") and field != "blank_diameter_mm":
                            geom[field] = {"value": value, "unit": "mm"}
                        elif field in ("pinion_teeth", "gear_teeth"):
                            geom[field] = {"value": value, "unit": "齿"}
                # The existing minimum/compare row is authoritative for submitted values.
                # Do not duplicate its field (e.g. shaft diameter).
                for row in result:
                    geom.pop(row["field"], None)
                if item["kind"] == "parallel_key":
                    geom.pop("nominal_length_mm", None)  # existing strength-row field includes suffix
                if geom:
                    result[0]["geometry_values"] = geom
            rows.extend(result)
        except (ValueError, TypeError, KeyError, OverflowError) as exc:
            rows.append(_row(name, str(item.get("kind", "input")), "无法核验", reason=str(exc)))
        kind = item.get("kind")
        if isinstance(kind, str) and kind in _SCOPES:
            for row in rows[start:]:
                row.update(scope=_SCOPES[kind], kind=kind)
    passed = bool(rows) and all(row["status"] in ("一致", "满足") for row in rows)
    return {"overall": "整体通过" if passed else "整体未通过",
            "tolerance_percent": tolerance, "default_tolerance_source": TOLERANCE_SOURCE,
            "scope": "仅本次声明的验算项；不代表完整设计或制造放行",
            "items": rows, **({"planned_ids": planned_ids} if planned_ids is not None else {})}
