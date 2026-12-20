"""Estimate-only assembly of the straight-spur-gear load-factor chain.

Uses Table 10-2 KA, Table 10-3 KHα/KFα, Figure 10-8 KV, Table 10-4 KHβ,
and Figure 10-13 KFβ. Figure-derived KV and KFβ are visual estimates, so the
assembled factors are always blocked from design release.
"""
from dataclasses import dataclass

from .gear_figure_10_8_kv import (
    SpurGearDynamicFactorEstimate,
    select_spur_gear_dynamic_factor_estimate,
)
from .gear_face_load_factor_chain import (
    SpurGearFaceLoadFactorChainEstimate,
    estimate_spur_gear_face_load_factors_from_table_10_4_and_figure_10_13,
)
from .spur_gear_strength import (
    SpurGearApplicationFactor,
    SpurGearTransverseLoadDistributionFactor,
    select_spur_gear_application_factor,
    select_spur_gear_transverse_load_distribution_factor,
)


@dataclass(frozen=True)
class SpurGearLoadFactorBundleEstimate:
    application_factor: SpurGearApplicationFactor
    dynamic_factor: SpurGearDynamicFactorEstimate
    transverse_distribution: SpurGearTransverseLoadDistributionFactor
    face_distribution: SpurGearFaceLoadFactorChainEstimate
    bending_load_factor_KF: float
    contact_load_factor_KH: float
    ka_ft_over_b_n_per_mm: float
    phi_d: float
    verification_status: str = "estimate_only"
    release_eligible: bool = False
    notes: str = (
        "The bundle combines source-backed table selections with visual estimates "
        "from Figures 10-8 and 10-13. It is not approved for design release."
    )


def estimate_straight_spur_gear_load_factor_bundle(
    *,
    load_condition: str,
    prime_mover_class: str,
    transmission_type: str,
    hardness_class: str,
    precision_grade: int,
    tangential_force_n: float,
    face_width_mm: float,
    pitch_diameter_mm: float,
    pinion_support_arrangement: str,
    curve_C: int,
    pitch_line_velocity_m_s: float,
    b_over_h,
    input_KHbeta_uncertainty: float = 0.0,
    allow_table_10_4_source_anomaly: bool = False,
) -> SpurGearLoadFactorBundleEstimate:
    """Assemble KA, KV, KFα/KHα, KFβ/KHβ for a straight spur gear.

    curve_C is an explicit Figure 10-8 curve selector; it is not inferred from
    precision_grade. phi_d is calculated as b/d1. Table 10-3 receives KA*Ft/b.
    If KA is only a lower bound and that lower bound falls below 100 N/mm, the
    Table 10-3 branch is ambiguous and this function refuses to guess it.
    """
    from math import isfinite

    for name, value in (
        ("tangential_force_n", tangential_force_n),
        ("face_width_mm", face_width_mm),
        ("pitch_diameter_mm", pitch_diameter_mm),
    ):
        if not isfinite(value) or value <= 0:
            raise ValueError(f"{name} must be finite and > 0")

    application = select_spur_gear_application_factor(
        load_condition, prime_mover_class, transmission_type
    )
    ka_ft_over_b = application.application_factor_KA * tangential_force_n / face_width_mm
    if application.is_lower_bound and ka_ft_over_b < 100.0:
        raise ValueError(
            "Table 10-2 KA is only a lower bound and KA*Ft/b may cross the "
            "Table 10-3 100 N/mm boundary; determine a justified KA before selecting KHα/KFα"
        )

    transverse = select_spur_gear_transverse_load_distribution_factor(
        hardness_class,
        precision_grade,
        ka_ft_over_b,
        gear_type="spur",
    )
    phi_d = face_width_mm / pitch_diameter_mm
    face = estimate_spur_gear_face_load_factors_from_table_10_4_and_figure_10_13(
        b_over_h=b_over_h,
        face_width_coefficient_phi_d=phi_d,
        face_width_mm=face_width_mm,
        hardness_class=hardness_class,
        pinion_support_arrangement=pinion_support_arrangement,
        precision_grade=precision_grade,
        input_KHbeta_uncertainty=input_KHbeta_uncertainty,
        allow_source_anomaly=allow_table_10_4_source_anomaly,
    )
    dynamic = select_spur_gear_dynamic_factor_estimate(
        curve_C, pitch_line_velocity_m_s
    )

    kf = (
        application.application_factor_KA
        * dynamic.dynamic_factor_KV
        * transverse.KFalpha
        * face.figure_10_13_estimate.KFbeta_estimate
    )
    kh = (
        application.application_factor_KA
        * dynamic.dynamic_factor_KV
        * transverse.KHalpha
        * face.table_10_4_selection.KHbeta
    )
    return SpurGearLoadFactorBundleEstimate(
        application_factor=application,
        dynamic_factor=dynamic,
        transverse_distribution=transverse,
        face_distribution=face,
        bending_load_factor_KF=kf,
        contact_load_factor_KH=kh,
        ka_ft_over_b_n_per_mm=ka_ft_over_b,
        phi_d=phi_d,
        verification_status="estimate_only",
        release_eligible=False,
        notes=(
            "KF=KA·KV·KFα·KFβ and KH=KA·KV·KHα·KHβ. "
            "KV and KFβ are source-image estimates; any lower-bound or source-anomaly "
            "flags remain attached to their component selections. No design release."
        ),
    )
