"""Surface-strengthening factor ranges from Appendix Tables 3-9 to 3-11.

The tables provide ranges. The function returns the documented range and does
not silently choose a favorable endpoint.
"""
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class ShaftStrengtheningFactorRange:
    table_id: str
    treatment_method: str
    specimen_diameter_min_mm: float
    specimen_diameter_max_mm: float
    stress_concentration_condition: str
    beta_q_min: float
    beta_q_max: float
    source_id: str
    printed_page: int
    pdf_page: int
    notes: str


_ROWS = (
    ("high_frequency_surface_quenching", "no_stress_concentration", 7, 20, 1.3, 1.6, "附表3-9", "quenched depth 0.9–1.5 mm; rotating bending"),
    ("high_frequency_surface_quenching", "no_stress_concentration", 30, 40, 1.2, 1.5, "附表3-9", "quenched depth 0.9–1.5 mm; rotating bending"),
    ("high_frequency_surface_quenching", "with_stress_concentration", 7, 20, 1.6, 2.8, "附表3-9", "severe stress concentration: use upper end"),
    ("high_frequency_surface_quenching", "with_stress_concentration", 30, 40, 1.5, 2.5, "附表3-9", "severe stress concentration: use upper end"),
    ("nitriding", "no_stress_concentration", 8, 15, 1.15, 1.25, "附表3-10", "layer 0.1–0.4 mm; surface hardness >64 HRC"),
    ("nitriding", "no_stress_concentration", 30, 40, 1.10, 1.15, "附表3-10", "layer 0.1–0.4 mm; surface hardness >64 HRC"),
    ("nitriding", "with_stress_concentration", 8, 15, 1.9, 3.0, "附表3-10", "layer 0.1–0.4 mm; surface hardness >64 HRC"),
    ("nitriding", "with_stress_concentration", 30, 40, 1.3, 2.0, "附表3-10", "layer 0.1–0.4 mm; surface hardness >64 HRC"),
    ("carburizing", "no_stress_concentration", 8, 15, 1.2, 2.1, "附表3-10", "carburized layer 0.2–0.6 mm"),
    ("carburizing", "no_stress_concentration", 30, 40, 1.1, 1.5, "附表3-10", "carburized layer 0.2–0.6 mm"),
    ("carburizing", "with_stress_concentration", 8, 15, 1.5, 2.5, "附表3-10", "carburized layer 0.2–0.6 mm"),
    ("carburizing", "with_stress_concentration", 30, 40, 1.2, 2.0, "附表3-10", "carburized layer 0.2–0.6 mm"),
    ("cyaniding", "no_stress_concentration", 10, 10, 1.8, 1.8, "附表3-10", "cyanided layer 0.2 mm; table gives one specimen diameter"),
    ("roller_burnishing", "no_stress_concentration", 7, 20, 1.2, 1.4, "附表3-11", "surface hardening by roller burnishing"),
    ("roller_burnishing", "no_stress_concentration", 30, 40, 1.1, 1.25, "附表3-11", "surface hardening by roller burnishing"),
    ("roller_burnishing", "with_stress_concentration", 7, 20, 1.5, 2.2, "附表3-11", "surface hardening by roller burnishing"),
    ("roller_burnishing", "with_stress_concentration", 30, 40, 1.3, 1.8, "附表3-11", "surface hardening by roller burnishing"),
    ("shot_peening", "no_stress_concentration", 7, 20, 1.1, 1.3, "附表3-11", "surface hardening by shot peening"),
    ("shot_peening", "no_stress_concentration", 30, 40, 1.1, 1.2, "附表3-11", "surface hardening by shot peening"),
    ("shot_peening", "with_stress_concentration", 7, 20, 1.4, 2.5, "附表3-11", "surface hardening by shot peening"),
    ("shot_peening", "with_stress_concentration", 30, 40, 1.1, 1.5, "附表3-11", "surface hardening by shot peening"),
)


def lookup_shaft_surface_strengthening_factor_range(
    treatment_method: str,
    specimen_diameter_mm: float,
    stress_concentration_condition: str,
) -> ShaftStrengtheningFactorRange:
    """Return exact Table 3-9/3-10/3-11 beta_q range for specified conditions."""
    if treatment_method not in {
        "high_frequency_surface_quenching", "nitriding", "carburizing",
        "cyaniding", "roller_burnishing", "shot_peening"
    }:
        raise ValueError("unsupported surface-strengthening treatment")
    if stress_concentration_condition not in (
        "no_stress_concentration", "with_stress_concentration"
    ):
        raise ValueError("invalid stress_concentration_condition")
    if not isfinite(specimen_diameter_mm) or specimen_diameter_mm <= 0:
        raise ValueError("specimen_diameter_mm must be finite and > 0")
    matches = [
        row for row in _ROWS
        if row[0] == treatment_method
        and row[1] == stress_concentration_condition
        and row[2] <= specimen_diameter_mm <= row[3]
    ]
    if len(matches) != 1:
        raise ValueError("no unique exact table diameter range matches these conditions")
    method, condition, dmin, dmax, qmin, qmax, table, notes = matches[0]
    printed_page = 48
    return ShaftStrengtheningFactorRange(
        table, method, dmin, dmax, condition, qmin, qmax,
        "BK-MD11-1to4", printed_page, 52, notes
    )
