"""Small dependency-free quantity model with explicit engineering units.

This is not a replacement for a full dimensional-analysis library. It provides
an intentionally limited, auditable unit set for current calculation modules.
"""
from dataclasses import dataclass
from math import isfinite


_UNIT_DATA = {
    "m": ("length", 1.0),
    "mm": ("length", 1e-3),
    "N": ("force", 1.0),
    "kN": ("force", 1e3),
    "N*m": ("torque", 1.0),
    "N*mm": ("torque", 1e-3),
    "Pa": ("pressure", 1.0),
    "MPa": ("pressure", 1e6),
    "GPa": ("pressure", 1e9),
    "kg": ("mass", 1.0),
    "s": ("time", 1.0),
    "rpm": ("rotational_speed", 1.0),
    "kW": ("power", 1e3),
    "W": ("power", 1.0),
    "1": ("dimensionless", 1.0),
}


@dataclass(frozen=True)
class Quantity:
    value: float
    unit: str

    def __post_init__(self) -> None:
        if self.unit not in _UNIT_DATA:
            raise ValueError(f"unsupported unit: {self.unit}")
        if not isfinite(self.value):
            raise ValueError("quantity value must be finite")

    @property
    def dimension(self) -> str:
        return _UNIT_DATA[self.unit][0]

    def to(self, target_unit: str) -> "Quantity":
        if target_unit not in _UNIT_DATA:
            raise ValueError(f"unsupported target unit: {target_unit}")
        target_dimension, target_scale = _UNIT_DATA[target_unit]
        if target_dimension != self.dimension:
            raise ValueError(
                f"incompatible dimensions: {self.dimension} and {target_dimension}"
            )
        base_value = self.value * _UNIT_DATA[self.unit][1]
        return Quantity(base_value / target_scale, target_unit)
