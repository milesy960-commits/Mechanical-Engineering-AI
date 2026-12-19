"""Source-backed shaft material allowable bending stress data.

Transcribed from Table 15-1 of 《机械设计》第十一版, printed pages 378-379
(PDF pages 381-382). No interpolation or automatic heat-treatment inference
is performed. Materials with a blank allowable-stress cell are not selectable
for the textbook bending-strength acceptance check.
"""
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class ShaftAllowableStress:
    material_grade: str
    heat_treatment: str
    blank_diameter_mm: float
    allowable_bending_stress_mpa: float
    source_id: str
    table_id: str
    printed_page: int
    pdf_page: int
    notes: str


@dataclass(frozen=True)
class _TableRow:
    material_grade: str
    heat_treatment: str
    min_blank_diameter_mm: float
    min_inclusive: bool
    max_blank_diameter_mm: float
    max_inclusive: bool
    allowable_mpa: float | None
    printed_page: int
    pdf_page: int
    notes: str


_ROWS = (
    _TableRow("Q235A", "hot_rolled_or_forged_air_cooled", 0, True, 100, True, 40, 378, 381, "用于不重要及受载荷不大的轴"),
    _TableRow("Q235A", "hot_rolled_or_forged_air_cooled", 100, False, 250, True, 40, 378, 381, "用于不重要及受载荷不大的轴"),
    _TableRow("45", "normalizing", 0, True, 100, True, 55, 378, 381, "应用最广泛"),
    _TableRow("45", "normalizing", 100, False, 300, True, 55, 378, 381, "应用最广泛"),
    _TableRow("45", "quenching_and_tempering", 0, True, 200, True, 60, 378, 381, "调质处理"),
    _TableRow("40Cr", "quenching_and_tempering", 0, True, 100, True, 70, 378, 381, "用于载荷较大而无很大冲击的重要轴"),
    _TableRow("40Cr", "quenching_and_tempering", 100, False, 300, True, 70, 378, 381, "用于载荷较大而无很大冲击的重要轴"),
    _TableRow("40CrNi", "quenching_and_tempering", 0, True, 100, True, 75, 378, 381, "用于很重要的轴"),
    _TableRow("40CrNi", "quenching_and_tempering", 100, False, 300, True, 75, 378, 381, "用于很重要的轴"),
    _TableRow("38SiMnMo", "quenching_and_tempering", 0, True, 100, True, 70, 378, 381, "用于重要的轴，性能接近40CrNi"),
    _TableRow("38SiMnMo", "quenching_and_tempering", 100, False, 300, True, 70, 378, 381, "用于重要的轴，性能接近40CrNi"),
    _TableRow("38CrMoAlA", "quenching_and_tempering", 0, True, 60, True, 75, 379, 382, "要求高耐磨性且热处理变形很小"),
    _TableRow("38CrMoAlA", "quenching_and_tempering", 60, False, 100, True, 75, 379, 382, "要求高耐磨性且热处理变形很小"),
    _TableRow("38CrMoAlA", "quenching_and_tempering", 100, False, 160, True, 75, 379, 382, "要求高耐磨性且热处理变形很小"),
    _TableRow("20Cr", "carburizing_quenching_and_tempering", 0, True, 60, True, 60, 379, 382, "渗碳淬火回火"),
    _TableRow("30Cr13", "quenching_and_tempering", 0, True, 100, True, 75, 379, 382, "用于腐蚀条件下的轴"),
    _TableRow("QT600-3", "as_cast_or_specified", 0, True, 999999, True, None, 379, 382, "教材表中未给许用弯曲应力"),
    _TableRow("QT800-2", "as_cast_or_specified", 0, True, 999999, True, None, 379, 382, "教材表中未给许用弯曲应力"),
)


def select_shaft_allowable_bending_stress(
    material_grade: str,
    heat_treatment: str,
    blank_diameter_mm: float,
) -> ShaftAllowableStress:
    """Select [sigma_-1] from Table 15-1 using exact material/treatment/blank-diameter range.

    Canonical heat-treatment keys are explicit, for example 'normalizing',
    'quenching_and_tempering', or 'carburizing_quenching_and_tempering'.
    The function does not infer heat treatment from material grade.
    """
    if not material_grade or not material_grade.strip():
        raise ValueError("material_grade is required")
    if not heat_treatment or not heat_treatment.strip():
        raise ValueError("heat_treatment is required")
    if not isfinite(blank_diameter_mm) or blank_diameter_mm <= 0:
        raise ValueError("shaft_diameter_mm must be finite and > 0")

    matches = []
    for row in _ROWS:
        if row.material_grade != material_grade.strip():
            continue
        if row.heat_treatment != heat_treatment.strip():
            continue
        lower_ok = (
            shaft_diameter_mm >= row.min_blank_diameter_mm
            if row.min_inclusive
            else shaft_diameter_mm > row.min_diameter_mm
        )
        upper_ok = (
            shaft_diameter_mm <= row.max_blank_diameter_mm
            if row.max_inclusive
            else shaft_diameter_mm < row.max_diameter_mm
        )
        if lower_ok and upper_ok:
            matches.append(row)

    if not matches:
        raise ValueError(
            "no Table 15-1 row matches the specified material, heat treatment "
            "and blank diameter"
        )
    if len(matches) != 1:
        raise ValueError("ambiguous Table 15-1 material selection")
    row = matches[0]
    if row.allowable_mpa is None:
        raise ValueError(
            f"Table 15-1 does not provide allowable bending stress for "
            f"{material_grade}; independent material data is required"
        )
    return ShaftAllowableStress(
        material_grade, heat_treatment, shaft_diameter_mm, row.allowable_mpa,
        "BK-MD11-1to4", "表15-1", row.printed_page, row.pdf_page, row.notes
    )
