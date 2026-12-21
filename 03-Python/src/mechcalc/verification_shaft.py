"""Scoped shaft checks; see MD11 Chapter 15 for limitations."""
from mechcalc.machine_elements.shaft_preliminary_sizing import calculate_preliminary_shaft_diameter
from mechcalc.machine_elements.shaft_strength import evaluate_textbook_shaft_bending_strength
from mechcalc.transmission.verification_geometry import positive
from mechcalc.verification import _fields, _finite, _minimum, _basis

TORSION_SOURCE = "濮良贵等《机械设计》第十一版，表15-3、式15-2/15-3，p.386–387/PDF389–390"
BENDING_SOURCE = "濮良贵等《机械设计》第十一版，表15-1 p.378–379/PDF381–382；式15-5 p.388–389/PDF391–392"


def torsion(item, inputs, submitted):
    _fields(inputs, ("material_group", "power_kw", "speed_rpm", "hollow_ratio", "keyway_count",
                     "keyway_allowance_percent", "sizing_basis", "coefficient_value", "selection_basis"))
    _fields(submitted, ("diameter_mm",))
    _basis(inputs["selection_basis"])
    value = positive(inputs["coefficient_value"], "coefficient_value")
    basis = inputs["sizing_basis"]
    if basis not in ("table_a0", "table_allowable_shear_mpa"):
        raise ValueError("select A0 or allowable shear from Table 15-3")
    beta = _finite(inputs["hollow_ratio"], "hollow_ratio")
    count = inputs["keyway_count"]
    if type(count) is not int or count not in (0, 1, 2):
        raise ValueError("keyway_count must be integer 0, 1 or 2")
    if beta != 0 and not 0.5 <= beta <= 0.6:
        raise ValueError("only solid shaft or typical hollow ratio 0.5–0.6 supported")
    if beta and count:
        raise ValueError("hollow shaft with keyway outside this preliminary check")
    result = calculate_preliminary_shaft_diameter(
        inputs["material_group"], value if basis == "table_allowable_shear_mpa" else None,
        positive(inputs["power_kw"], "power_kw"), positive(inputs["speed_rpm"], "speed_rpm"),
        hollow_ratio=beta, keyway_count=count,
        keyway_allowance_percent=_finite(inputs["keyway_allowance_percent"], "keyway_allowance_percent"),
        coefficient_a0=value if basis == "table_a0" else None)
    return [_minimum(item, "diameter_mm", submitted["diameter_mm"], result.adjusted_minimum_diameter_mm,
                     "mm", TORSION_SOURCE, coefficient_a0=result.coefficient_a0,
                     allowable_torsional_shear_mpa=result.allowable_torsional_shear_mpa,
                     base_minimum_diameter_mm=result.base_minimum_diameter_mm,
                     keyway_allowance_percent=result.keyway_allowance_percent,
                     selection_basis=inputs["selection_basis"])]


def bending(item, inputs, submitted):
    _fields(inputs, ("material_grade", "heat_treatment", "blank_diameter_mm", "bending_moment_nm",
                     "torque_nm", "torque_load_case", "section_model", "bending_cycle", "selection_basis"))
    _fields(submitted, ("diameter_mm",))
    _basis(inputs["selection_basis"])
    if inputs["section_model"] != "nominal_solid_round" or inputs["bending_cycle"] != "symmetric":
        raise ValueError("only nominal solid circular section and symmetric bending cycle supported")
    d = positive(submitted["diameter_mm"], "diameter_mm")
    blank = positive(inputs["blank_diameter_mm"], "blank_diameter_mm")
    if d > blank:
        raise ValueError("finished diameter exceeds material blank diameter")
    m = _finite(inputs["bending_moment_nm"], "bending_moment_nm")
    t = _finite(inputs["torque_nm"], "torque_nm")
    if m < 0 or t < 0 or m + t == 0:
        raise ValueError("moments must be nonnegative magnitudes and not both zero")
    args = (m, t, inputs["torque_load_case"], inputs["material_grade"], inputs["heat_treatment"])
    # Invert the existing engine at a fixed 1 m reference, independently of candidate diameter.
    reference = evaluate_textbook_shaft_bending_strength(1.0, *args, blank_diameter_mm=blank)
    required = 1000 * reference.utilization_ratio ** (1 / 3)
    result = evaluate_textbook_shaft_bending_strength(d / 1000, *args, blank_diameter_mm=blank)
    return [_minimum(item, "diameter_mm", d, required, "mm", BENDING_SOURCE,
                     equivalent_stress_mpa=result.equivalent_stress.equivalent_stress_pa / 1e6,
                     allowable_bending_stress_mpa=result.allowable_stress.allowable_bending_stress_mpa,
                     alpha=result.equivalent_stress.alpha, selection_basis=inputs["selection_basis"])]
