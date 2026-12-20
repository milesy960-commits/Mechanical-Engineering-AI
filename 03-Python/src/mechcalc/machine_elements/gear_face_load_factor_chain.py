"""Conservative KHβ→KFβ factor chain for cylindrical gears.

Table 10-4 supplies source-transcribed KHβ on exact grid cells. Figure 10-13
then estimates KFβ from KHβ and b/h. Because Figure 10-13 values are visual
source-image estimates, the combined result is always non-release.
"""
from dataclasses import dataclass

from .gear_figure_10_13_kfbeta import (
    SpurGearFaceLoadFactorEstimate,
    estimate_spur_gear_face_load_factor_from_figure_10_13,
)
from .gear_table_10_4 import (
    SpurGearFaceLoadDistributionFactor,
    select_spur_gear_face_load_distribution_factor,
)


@dataclass(frozen=True)
class SpurGearFaceLoadFactorChainEstimate:
    table_10_4_selection: SpurGearFaceLoadDistributionFactor
    figure_10_13_estimate: SpurGearFaceLoadFactorEstimate
    b_over_h: str
    verification_status: str = "estimate_only"
    release_eligible: bool = False
    notes: str = (
        "KHβ is transcribed from an exact Table 10-4 cell; KFβ is estimated "
        "from Figure 10-13. The chain is not approved for design release."
    )


def estimate_spur_gear_face_load_factors_from_table_10_4_and_figure_10_13(
    *,
    b_over_h,
    face_width_coefficient_phi_d: float,
    face_width_mm: float,
    hardness_class: str,
    pinion_support_arrangement: str,
    precision_grade: int,
    input_KHbeta_uncertainty: float = 0.0,
    allow_source_anomaly: bool = False,
) -> SpurGearFaceLoadFactorChainEstimate:
    """Select KHβ from Table 10-4, then estimate KFβ from Figure 10-13.

    Table 10-4 requires exact grid inputs and blocks known anomalous printed
    cells unless allow_source_anomaly=True. Figure 10-13 uses the selected
    KHβ and explicit b/h curve, interpolates only inside its sampled domain,
    and always returns estimate-only. No factor is guessed or extrapolated.
    """
    kh = select_spur_gear_face_load_distribution_factor(
        face_width_coefficient_phi_d=face_width_coefficient_phi_d,
        face_width_mm=face_width_mm,
        hardness_class=hardness_class,
        pinion_support_arrangement=pinion_support_arrangement,
        precision_grade=precision_grade,
        allow_source_anomaly=allow_source_anomaly,
    )
    kf = estimate_spur_gear_face_load_factor_from_figure_10_13(
        b_over_h,
        kh.KHbeta,
        input_KHbeta_uncertainty=input_KHbeta_uncertainty,
    )
    return SpurGearFaceLoadFactorChainEstimate(
        table_10_4_selection=kh,
        figure_10_13_estimate=kf,
        b_over_h=kf.b_over_h,
        verification_status="estimate_only",
        release_eligible=False,
        notes=(
            "Table 10-4 KHβ exact-cell transcription is retained with its source "
            "anomaly flag; Figure 10-13 KFβ remains a visual estimate. "
            "The combined KHβ/KFβ result is not approved for design release."
        ),
    )
