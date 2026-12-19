"""Coupling service factor, design torque and rating checks from Chapter 14.

Source: 《机械设计》第十一版, Table 14-1 and Eqs. (14-1) to (14-3),
printed pages 367–368 (PDF physical pages 370–371).
"""
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class CouplingServiceFactor:
    driven_machine_category: str
    prime_mover: str
    service_factor_KA: float
    source_id: str
    table_id: str
    printed_page: int
    pdf_page: int


@dataclass(frozen=True)
class CouplingCatalogEntry:
    model: str
    coupling_type: str
    standard: str
    rated_torque_nm: float
    maximum_speed_rpm: float
    left_bore_diameter_mm: float
    left_bore_length_mm: float
    right_bore_diameter_mm: float
    right_bore_length_mm: float
    source_description: str


@dataclass(frozen=True)
class CouplingSelectionCheck:
    theoretical_torque_nm: float
    service_factor_KA: float
    design_torque_nm: float
    rated_torque_nm: float
    operating_speed_rpm: float
    maximum_speed_rpm: float
    left_shaft_diameter_mm: float
    left_bore_diameter_mm: float
    right_shaft_diameter_mm: float
    right_bore_diameter_mm: float
    left_shaft_extension_mm: float
    left_bore_length_mm: float
    right_shaft_extension_mm: float
    right_bore_length_mm: float
    torque_passes: bool
    speed_passes: bool
    left_bore_passes: bool
    right_bore_passes: bool
    left_length_passes: bool
    right_length_passes: bool
    passes: bool


_SERVICE_FACTORS = {
    "I": (1.3, 1.5, 1.8, 2.2),
    "II": (1.5, 1.7, 2.0, 2.4),
    "III": (1.7, 1.9, 2.2, 2.6),
    "IV": (1.9, 2.1, 2.4, 2.8),
    "V": (2.3, 2.5, 2.8, 3.2),
    "VI": (3.1, 3.3, 3.6, 4.0),
}
_PRIME_MOVER_INDEX = {
    "electric_motor_or_turbine": 0,
    "four_or_more_cylinder_engine": 1,
    "two_cylinder_engine": 2,
    "single_cylinder_engine": 3,
}


def select_coupling_service_factor(
    driven_machine_category: str,
    prime_mover: str,
) -> CouplingServiceFactor:
    """Lookup Table 14-1; driven-machine category must be chosen by load analysis."""
    if driven_machine_category not in _SERVICE_FACTORS:
        raise ValueError("driven_machine_category must be I, II, III, IV, V or VI")
    if prime_mover not in _PRIME_MOVER_INDEX:
        raise ValueError("unsupported prime_mover")
    value = _SERVICE_FACTORS[driven_machine_category][
        _PRIME_MOVER_INDEX[prime_mover]
    ]
    return CouplingServiceFactor(
        driven_machine_category, prime_mover, value,
        "BK-MD11-1to4", "表14-1", 367, 370
    )


def calculate_coupling_design_torque(
    theoretical_torque_nm: float,
    service_factor_KA: float,
) -> float:
    """Calculate Tca=KA*T, textbook Eq. (14-1)."""
    if not isfinite(theoretical_torque_nm) or theoretical_torque_nm <= 0:
        raise ValueError("theoretical_torque_nm must be finite and > 0")
    if not isfinite(service_factor_KA) or service_factor_KA <= 0:
        raise ValueError("service_factor_KA must be finite and > 0")
    return theoretical_torque_nm * service_factor_KA


def check_coupling_selection(
    theoretical_torque_nm: float,
    service_factor_KA: float,
    operating_speed_rpm: float,
    catalog_entry: CouplingCatalogEntry,
    left_shaft_diameter_mm: float,
    right_shaft_diameter_mm: float,
    left_shaft_extension_mm: float,
    right_shaft_extension_mm: float,
) -> CouplingSelectionCheck:
    """Check torque, speed, bore diameter and shaft extension against catalogue entry."""
    positive = {
        "operating_speed_rpm": operating_speed_rpm,
        "left_shaft_diameter_mm": left_shaft_diameter_mm,
        "right_shaft_diameter_mm": right_shaft_diameter_mm,
        "left_shaft_extension_mm": left_shaft_extension_mm,
        "right_shaft_extension_mm": right_shaft_extension_mm,
        "rated_torque_nm": catalog_entry.rated_torque_nm,
        "maximum_speed_rpm": catalog_entry.maximum_speed_rpm,
        "left_bore_diameter_mm": catalog_entry.left_bore_diameter_mm,
        "left_bore_length_mm": catalog_entry.left_bore_length_mm,
        "right_bore_diameter_mm": catalog_entry.right_bore_diameter_mm,
        "right_bore_length_mm": catalog_entry.right_bore_length_mm,
    }
    for name, value in positive.items():
        if not isfinite(value) or value <= 0:
            raise ValueError(f"{name} must be finite and > 0")
    design_torque = calculate_coupling_design_torque(
        theoretical_torque_nm, service_factor_KA
    )
    torque_ok = design_torque <= catalog_entry.rated_torque_nm
    speed_ok = operating_speed_rpm <= catalog_entry.maximum_speed_rpm
    left_bore_ok = abs(left_shaft_diameter_mm - catalog_entry.left_bore_diameter_mm) < 1e-9
    right_bore_ok = abs(right_shaft_diameter_mm - catalog_entry.right_bore_diameter_mm) < 1e-9
    left_length_ok = left_shaft_extension_mm <= catalog_entry.left_bore_length_mm
    right_length_ok = right_shaft_extension_mm <= catalog_entry.right_bore_length_mm
    passes = all((
        torque_ok, speed_ok, left_bore_ok, right_bore_ok,
        left_length_ok, right_length_ok
    ))
    return CouplingSelectionCheck(
        theoretical_torque_nm, service_factor_KA, design_torque,
        catalog_entry.rated_torque_nm, operating_speed_rpm,
        catalog_entry.maximum_speed_rpm,
        left_shaft_diameter_mm, catalog_entry.left_bore_diameter_mm,
        right_shaft_diameter_mm, catalog_entry.right_bore_diameter_mm,
        left_shaft_extension_mm, catalog_entry.left_bore_length_mm,
        right_shaft_extension_mm, catalog_entry.right_bore_length_mm,
        torque_ok, speed_ok, left_bore_ok, right_bore_ok,
        left_length_ok, right_length_ok, passes
    )
