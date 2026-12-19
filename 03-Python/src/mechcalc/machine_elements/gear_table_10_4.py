"""Source-backed exact-grid lookup for involute cylindrical-gear KHβ."""

from dataclasses import dataclass
from math import isfinite

from .gear_table_10_4_data import (
    TABLE_10_4_COLUMNS,
    TABLE_10_4_KHBETA,
    TABLE_10_4_SOURCE_ANOMALIES,
)


@dataclass(frozen=True)
class SpurGearFaceLoadDistributionFactor:
    face_width_coefficient_phi_d: float
    face_width_mm: float
    hardness_class: str
    pinion_support_arrangement: str
    precision_grade: int
    KHbeta: float
    is_source_anomaly: bool
    source_id: str = "BK-MD11-1to4"
    table_id: str = "表10-4"
    printed_page: int = 209
    pdf_page: int = 212
    interpolation: str = "exact_grid_only"
    notes: str = ""


def select_spur_gear_face_load_distribution_factor(
    face_width_coefficient_phi_d: float,
    face_width_mm: float,
    hardness_class: str,
    pinion_support_arrangement: str,
    precision_grade: int,
    *,
    allow_source_anomaly: bool = False,
) -> SpurGearFaceLoadDistributionFactor:
    """Select Table 10-4 KHβ for involute cylindrical gears.

    For cylindrical gears, φd=b/d1 (textbook printed p.208). This lookup
    requires exact table grid values and never interpolates or extrapolates.
    Table 10-4 provides KHβ only; KFβ is obtained separately from Fig.10-13.
    """
    if not isfinite(face_width_coefficient_phi_d):
        raise ValueError("face_width_coefficient_phi_d must be finite")
    phi = next(
        (grid for grid in (0.2, 0.4, 0.6, 0.8, 1.0, 1.2)
         if abs(face_width_coefficient_phi_d - grid) <= 1e-9),
        None,
    )
    if phi is None:
        raise ValueError("Table 10-4 φd must be one of 0.2, 0.4, 0.6, 0.8, 1.0, 1.2")
    if not isfinite(face_width_mm) or face_width_mm not in (40, 80, 120, 160, 200):
        raise ValueError("Table 10-4 face_width_mm must be an exact grid value: 40, 80, 120, 160, 200")
    if hardness_class not in ("soft", "hard"):
        raise ValueError("hardness_class must be 'soft' or 'hard'")
    if pinion_support_arrangement not in ("symmetric", "asymmetric", "cantilever"):
        raise ValueError("pinion_support_arrangement must be symmetric, asymmetric, or cantilever")
    if not isinstance(precision_grade, int) or isinstance(precision_grade, bool):
        raise ValueError("precision_grade must be an integer")
    allowed = (6, 7, 8) if hardness_class == "soft" else (5, 6)
    if precision_grade not in allowed:
        raise ValueError(f"precision grade for {hardness_class}-tooth gear must be one of {allowed}")

    key = (phi, int(face_width_mm))
    if key not in TABLE_10_4_KHBETA:
        raise ValueError("Table 10-4 has no exact row for the supplied geometry")
    column = TABLE_10_4_COLUMNS.index(
        (hardness_class, pinion_support_arrangement, precision_grade)
    )
    value = TABLE_10_4_KHBETA[key][column]
    anomaly_key = (
        phi, int(face_width_mm), hardness_class,
        pinion_support_arrangement, precision_grade,
    )
    is_anomaly = anomaly_key in TABLE_10_4_SOURCE_ANOMALIES
    if is_anomaly and not allow_source_anomaly:
        raise ValueError(
            f"Table 10-4 source anomaly at {anomaly_key}: printed KHβ={value}; "
            "manual source/errata review is required before use"
        )
    notes = (
        "Value transcribed from source image; exact table cell."
        if not is_anomaly else
        "Source image visibly prints this discontinuous value; retained as printed, "
        "but use is blocked by default pending errata/independent-source review."
    )
    return SpurGearFaceLoadDistributionFactor(
        phi, float(face_width_mm), hardness_class,
        pinion_support_arrangement, precision_grade, value,
        is_anomaly, notes=notes,
    )
