"""Source-backed shaft allowable bending stress data from Table 15-1.

Table diameter ranges are blank diameters (毛坯直径), not finished shaft
diameters. Printed pages 378-379; PDF pages 381-382. No interpolation or
automatic heat-treatment inference is performed.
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
class ShaftFatigueLimits:
    material_grade: str
    heat_treatment: str
    blank_diameter_mm: float
    bending_fatigue_limit_mpa: float
    shear_fatigue_limit_mpa: float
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
    bending_fatigue_limit_mpa: float
    shear_fatigue_limit_mpa: float
    printed_page: int
    pdf_page: int
    notes: str


_ROWS = (
    _TableRow("Q235A", "hot_rolled_or_forged_air_cooled", 0, True, 100, True, 40, 170, 105, 378, 381, "用于不重要及受载荷不大的轴"),
    _TableRow("Q235A", "hot_rolled_or_forged_air_cooled", 100, False, 250, True, 40, 170, 105, 378, 381, "用于不重要及受载荷不大的轴"),
    _TableRow("45", "normalizing", 0, True, 100, True, 55, 255, 140, 378, 381, "应用最广泛"),
    _TableRow("45", "normalizing", 100, False, 300, True, 55, 245, 135, 378, 381, "应用最广泛"),
    _TableRow("45", "quenching_and_tempering", 0, True, 200, True, 60, 275, 155, 378, 381, "调质处理"),
    _TableRow("40Cr", "quenching_and_tempering", 0, True, 100, True, 70, 355, 200, 378, 381, "用于载荷较大而无很大冲击的重要轴"),
    _TableRow("40Cr", "quenching_and_tempering", 100, False, 300, True, 70, 335, 185, 378, 381, "用于载荷较大而无很大冲击的重要轴"),
    _TableRow("40CrNi", "quenching_and_tempering", 0, True, 100, True, 75, 430, 260, 378, 381, "用于很重要的轴"),
    _TableRow("40CrNi", "quenching_and_tempering", 100, False, 300, True, 75, 370, 210, 378, 381, "用于很重要的轴"),
    _TableRow("38SiMnMo", "quenching_and_tempering", 0, True, 100, True, 70, 365, 210, 378, 381, "用于重要的轴，性能接近40CrNi"),
    _TableRow("38SiMnMo", "quenching_and_tempering", 100, False, 300, True, 70, 345, 195, 378, 381, "用于重要的轴，性能接近40CrNi"),
    _TableRow("38CrMoAlA", "quenching_and_tempering", 0, True, 60, True, 75, 440, 280, 379, 382, "要求高耐磨性且热处理变形很小"),
    _TableRow("38CrMoAlA", "quenching_and_tempering", 60, False, 100, True, 75, 410, 270, 379, 382, "要求高耐磨性且热处理变形很小"),
    _TableRow("38CrMoAlA", "quenching_and_tempering", 100, False, 160, True, 75, 375, 220, 379, 382, "要求高耐磨性且热处理变形很小"),
    _TableRow("20Cr", "carburizing_quenching_and_tempering", 0, True, 60, True, 60, 305, 160, 379, 382, "渗碳淬火回火"),
    _TableRow("30Cr13", "quenching_and_tempering", 0, True, 100, True, 75, 395, 230, 379, 382, "用于腐蚀条件下的轴"),
    _TableRow("QT600-3", "as_cast_or_specified", 0, True, 999999, True, None, 215, 185, 379, 382, "教材表中未给许用弯曲应力"),
    _TableRow("QT800-2", "as_cast_or_specified", 0, True, 999999, True, None, 290, 250, 379, 382, "教材表中未给许用弯曲应力"),
)


def select_shaft_allowable_bending_stress(
    material_grade: str,
    heat_treatment: str,
    blank_diameter_mm: float,
) -> ShaftAllowableStress:
    """Select [sigma_-1] by exact material, heat treatment and blank diameter.

    Canonical heat-treatment keys include 'normalizing',
    'quenching_and_tempering', and 'carburizing_quenching_and_tempering'.
    The function does not infer heat treatment from material grade.
    """
    if not material_grade or not material_grade.strip():
        raise ValueError("material_grade is required")
    if not heat_treatment or not heat_treatment.strip():
        raise ValueError("heat_treatment is required")
    if not isfinite(blank_diameter_mm) or blank_diameter_mm <= 0:
        raise ValueError("blank_diameter_mm must be finite and > 0")

    matches = []
    for row in _ROWS:
        if row.material_grade != material_grade.strip():
            continue
        if row.heat_treatment != heat_treatment.strip():
            continue
        lower_ok = (
            blank_diameter_mm >= row.min_blank_diameter_mm
            if row.min_inclusive
            else blank_diameter_mm > row.min_blank_diameter_mm
        )
        upper_ok = (
            blank_diameter_mm <= row.max_blank_diameter_mm
            if row.max_inclusive
            else blank_diameter_mm < row.max_blank_diameter_mm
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
        material_grade, heat_treatment, blank_diameter_mm, row.allowable_mpa,
        "BK-MD11-1to4", "表15-1", row.printed_page, row.pdf_page, row.notes
    )


def select_shaft_fatigue_limits(
    material_grade: str,
    heat_treatment: str,
    blank_diameter_mm: float,
) -> ShaftFatigueLimits:
    """Select bending/shear fatigue limits from Table 15-1 with exact provenance.

    Diameter is the raw-material blank diameter, not a finished shaft segment
    diameter. No interpolation or heat-treatment inference is performed.
    """
    if not material_grade or not material_grade.strip():
        raise ValueError("material_grade is required")
    if not heat_treatment or not heat_treatment.strip():
        raise ValueError("heat_treatment is required")
    if not isfinite(blank_diameter_mm) or blank_diameter_mm <= 0:
        raise ValueError("blank_diameter_mm must be finite and > 0")

    matches = []
    for row in _ROWS:
        if row.material_grade != material_grade.strip():
            continue
        if row.heat_treatment != heat_treatment.strip():
            continue
        lower_ok = (
            blank_diameter_mm >= row.min_blank_diameter_mm
            if row.min_inclusive
            else blank_diameter_mm > row.min_blank_diameter_mm
        )
        upper_ok = (
            blank_diameter_mm <= row.max_blank_diameter_mm
            if row.max_inclusive
            else blank_diameter_mm < row.max_blank_diameter_mm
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
    return ShaftFatigueLimits(
        material_grade.strip(), heat_treatment.strip(), blank_diameter_mm,
        row.bending_fatigue_limit_mpa, row.shear_fatigue_limit_mpa,
        "BK-MD11-1to4", "表15-1", row.printed_page, row.pdf_page, row.notes
    )
