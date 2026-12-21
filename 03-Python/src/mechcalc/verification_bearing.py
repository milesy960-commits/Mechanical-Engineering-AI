"""Basic rating life verification for explicitly identified bearing arrangements."""
from mechcalc.machine_elements.rolling_bearings import (
    calculate_bearing_basic_rating_life, calculate_bearing_dynamic_equivalent_load,
    calculate_required_bearing_dynamic_capacity, select_bearing_load_factor_range,
    select_deep_groove_ball_dynamic_factors, select_angular_contact_ball_dynamic_factors,
    select_paired_ac_ball_dynamic_factors, select_tapered_roller_dynamic_factors,
    select_bearing_temperature_factor,
)
from mechcalc.transmission.verification_geometry import positive
from mechcalc.verification import _basis, _fields, _finite, _minimum

SOURCE = "濮良贵等《机械设计》第十一版，p.335–337/PDF338–340，式13-4/5/6/8a与表13-4/5/6；成对AC见例题13-3 p.357–358/PDF360–361"


def bearing_life(item, inputs, submitted):
    _fields(inputs, ("radial_load_n", "axial_load_n", "speed_rpm", "required_life_hours",
                     "load_regime", "reliability_percent", "temperature_condition", "temperature_basis",
                     "load_condition", "load_factor_fd", "load_factor_basis"))
    if inputs["load_regime"] != "constant_rotating" or _finite(inputs["reliability_percent"], "reliability_percent") != 90:
        raise ValueError("only constant rotating load/speed and L10 (90% reliability) supported")
    if inputs["temperature_condition"] != "standard_le_120_c":
        raise ValueError("only standard-temperature Table 13-4 region (ft=1) supported")
    _basis(inputs["temperature_basis"])
    _basis(inputs["load_factor_basis"])
    fr = positive(inputs["radial_load_n"], "radial_load_n")
    fa = _finite(inputs["axial_load_n"], "axial_load_n")
    if fa < 0:
        raise ValueError("axial load must be total magnitude for the identified bearing/support")
    n = positive(inputs["speed_rpm"], "speed_rpm")
    life_required = positive(inputs["required_life_hours"], "required_life_hours")
    fd = positive(inputs["load_factor_fd"], "load_factor_fd")
    bounds = select_bearing_load_factor_range(inputs["load_condition"])
    if not bounds.minimum <= fd <= bounds.maximum:
        raise ValueError("fd outside applicable Table 13-6 range")
    common = ("model", "bearing_type", "basic_dynamic_capacity_n", "capacity_input_source", "capacity_source_type", "rating_arrangement")
    if not isinstance(submitted, dict):
        raise ValueError("submitted must be a JSON object")
    kind = submitted.get("bearing_type")
    extra = {"deep_groove_ball_60000": ("basic_static_capacity_n",),
             "tapered_roller_30000": ("e_limit_from_catalog", "Y_factor_from_catalog")}.get(kind, ())
    _fields(submitted, common + extra)
    model = _basis(submitted["model"])
    rating_source = _basis(submitted["capacity_input_source"])
    if submitted["capacity_source_type"] not in ("verified_catalog", "verified_textbook") or model not in rating_source:
        raise ValueError("verified rating source must identify submitted model and edition/page or catalogue locator")
    c = positive(submitted["basic_dynamic_capacity_n"], "basic_dynamic_capacity_n")
    pair = kind == "paired_70000AC_25deg"
    if submitted["rating_arrangement"] != ("face_or_back_to_back_pair" if pair else "single"):
        raise ValueError("rating arrangement must match bearing type; never use single C for a pair")
    exponent = 3.0
    if pair:
        x, y = select_paired_ac_ball_dynamic_factors(fr, fa)
    elif kind == "deep_groove_ball_60000":
        f = select_deep_groove_ball_dynamic_factors(fr, fa, positive(submitted["basic_static_capacity_n"], "basic_static_capacity_n"))
        x, y = f.X, f.Y
    elif kind in ("70000AC_25deg", "70000B_40deg"):
        f = select_angular_contact_ball_dynamic_factors(kind, fr, fa)
        x, y = f.X, f.Y
    elif kind == "tapered_roller_30000":
        f = select_tapered_roller_dynamic_factors(fr, fa, e_limit_from_catalog=positive(submitted["e_limit_from_catalog"], "e_limit_from_catalog"),
                                                 Y_factor_from_catalog=positive(submitted["Y_factor_from_catalog"], "Y_factor_from_catalog"))
        x, y, exponent = f.X, f.Y, 10/3
    else:
        raise ValueError("unsupported bearing type/arrangement; no guessed X/Y factors")
    p = calculate_bearing_dynamic_equivalent_load(fr, fa, x, y, fd)
    ft = select_bearing_temperature_factor(120)  # upper edge of the explicitly selected table interval
    required = calculate_required_bearing_dynamic_capacity(p, n, life_required, life_exponent=exponent, temperature_factor=ft)
    result = calculate_bearing_basic_rating_life(c, p, n, life_exponent=exponent, temperature_factor=ft)
    return [_minimum(item, "basic_dynamic_capacity_n", c, required, "N", SOURCE,
                     model=model, bearing_type=kind, rating_arrangement=submitted["rating_arrangement"],
                     capacity_input_source=rating_source, capacity_source_type=submitted["capacity_source_type"],
                     catalog_parameters={k: submitted[k] for k in extra},
                     X=x, Y=y, load_factor_fd=fd, load_factor_basis=inputs["load_factor_basis"],
                     equivalent_dynamic_load_n=p, life_exponent=exponent, temperature_factor=ft,
                     temperature_basis=inputs["temperature_basis"], reliability_percent=90,
                     calculated_life_hours=_finite(result.basic_rating_life_hours, "calculated_life_hours"),
                     required_life_hours=life_required)]
