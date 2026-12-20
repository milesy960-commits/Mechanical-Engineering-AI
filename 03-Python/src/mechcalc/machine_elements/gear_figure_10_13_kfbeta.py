"""Estimate-only inverse lookup for gear face-load factors from Figure 10-13.

The textbook chart has KFβ on the horizontal axis and KHβ on the vertical
axis. Given b/h and KHβ, this function estimates KFβ by piecewise-linear
inverse interpolation along the selected source-traced curve. It never
extrapolates and never returns a design-release value.
"""
from dataclasses import dataclass
from math import hypot, isfinite, sqrt

from .gear_figure_10_13_kfbeta_data import (
    FIGURE_10_13_KFBETA_SAMPLES,
    FIGURE_10_13_SOURCE,
)


@dataclass(frozen=True)
class SpurGearFaceLoadFactorEstimate:
    b_over_h: str
    KHbeta_input: float
    KFbeta_estimate: float
    value_uncertainty: float
    interpolation: str
    source_id: str = "BK-MD11-1to4"
    figure_id: str = "图10-13"
    printed_page: int = 210
    pdf_page: int = 213
    verification_status: str = "estimate_only"
    is_extrapolated: bool = False
    release_eligible: bool = False
    notes: str = (
        "Inverse piecewise-linear interpolation of source-image centerline estimates; "
        "reading halfwidths include conservative full-span scan/grid-skew bounds by "
        "linear worst-case addition; curve identity and material/engineering "
        "uncertainty remain unresolved. Not approved for design release."
    )


def _normalize_b_over_h(value):
    if isinstance(value, bool):
        raise ValueError("b_over_h must be one of inf, 12, 6, 4, or 3")
    if isinstance(value, str):
        key = value.strip().lower().replace("∞", "inf")
        if key in ("inf", "+inf", "infinity", "+infinity"):
            return "inf"
        try:
            numeric = float(key)
        except ValueError as exc:
            raise ValueError("b_over_h must be one of inf, 12, 6, 4, or 3") from exc
    else:
        try:
            numeric = float(value)
        except (TypeError, ValueError) as exc:
            raise ValueError("b_over_h must be one of inf, 12, 6, 4, or 3") from exc
    if numeric == float("inf"):
        return "inf"
    if not isfinite(numeric):
        raise ValueError("b_over_h must be finite or positive infinity")
    for allowed in (12.0, 6.0, 4.0, 3.0):
        if abs(numeric - allowed) <= 1e-9:
            return str(int(allowed))
    raise ValueError("b_over_h must be one of inf, 12, 6, 4, or 3")


def estimate_spur_gear_face_load_factor_from_figure_10_13(
    b_over_h,
    KHbeta: float,
    *,
    input_KHbeta_uncertainty: float = 0.0,
) -> SpurGearFaceLoadFactorEstimate:
    """Estimate KFβ from chart inputs b/h and KHβ.

    Figure 10-13 is read as KFβ=f(KHβ | b/h). The curve is monotone over
    the digitized source domain. Piecewise-linear inverse interpolation is
    used between adjacent source samples; no extrapolation is allowed.

    input_KHbeta_uncertainty is an optional non-negative half-width for the
    supplied KHβ input. The source reading half-widths include a conservative
    scan/grid-skew bound; bounded half-widths are propagated by worst-case
    linear addition rather than assuming independent random errors.
    """
    key = _normalize_b_over_h(b_over_h)
    if not isfinite(KHbeta) or KHbeta <= 0:
        raise ValueError("KHbeta must be finite and > 0")
    if not isfinite(input_KHbeta_uncertainty) or input_KHbeta_uncertainty < 0:
        raise ValueError("input_KHbeta_uncertainty must be finite and >= 0")

    points = FIGURE_10_13_KFBETA_SAMPLES[key]
    target = float(KHbeta)
    kh_values = [point[1] for point in points]
    if target < kh_values[0] - 1e-12 or target > kh_values[-1] + 1e-12:
        raise ValueError(
            f"KHbeta outside Figure 10-13 sampled domain for b/h={key}: "
            f"{kh_values[0]} to {kh_values[-1]}; extrapolation is prohibited"
        )

    exact = next((i for i, point in enumerate(points) if abs(point[1] - target) <= 1e-12), None)
    if exact is not None:
        kf, kh, ukf, ukh = points[exact]
        slope = (points[min(exact + 1, len(points) - 1)][0] -
                 points[max(exact - 1, 0)][0]) / (
                 points[min(exact + 1, len(points) - 1)][1] -
                 points[max(exact - 1, 0)][1])
        interpolation = "exact_source_estimate"
        source_ukh = ukh
    else:
        upper = next(i for i, point in enumerate(points) if point[1] > target)
        lower = upper - 1
        kf0, kh0, ukf0, ukh0 = points[lower]
        kf1, kh1, ukf1, ukh1 = points[upper]
        ratio = (target - kh0) / (kh1 - kh0)
        kf = kf0 + ratio * (kf1 - kf0)
        slope = (kf1 - kf0) / (kh1 - kh0)
        ukf = ukf0 + ratio * (ukf1 - ukf0)
        source_ukh = ukh0 + ratio * (ukh1 - ukh0)
        interpolation = "piecewise_linear_inverse_interpolation_between_source_estimates"

    propagated_kh_uncertainty = source_ukh + input_KHbeta_uncertainty
    uncertainty = ukf + abs(slope) * propagated_kh_uncertainty
    return SpurGearFaceLoadFactorEstimate(
        b_over_h=key,
        KHbeta_input=target,
        KFbeta_estimate=kf,
        value_uncertainty=uncertainty,
        interpolation=interpolation,
        source_id=FIGURE_10_13_SOURCE["source_id"],
        figure_id=FIGURE_10_13_SOURCE["figure_id"],
        printed_page=FIGURE_10_13_SOURCE["printed_page"],
        pdf_page=FIGURE_10_13_SOURCE["pdf_page"],
        verification_status="estimate_only",
        is_extrapolated=False,
        release_eligible=False,
    )
