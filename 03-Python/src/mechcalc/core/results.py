"""Structured calculation result envelope."""
from dataclasses import dataclass
from typing import Mapping

from .provenance import FormulaProvenance
from .units import Quantity


@dataclass(frozen=True)
class CalculationResult:
    calculation_id: str
    method: str
    inputs: Mapping[str, Quantity]
    outputs: Mapping[str, Quantity]
    assumptions: tuple[str, ...]
    formulae: tuple[FormulaProvenance, ...]
    software_version: str

    def __post_init__(self) -> None:
        if not self.calculation_id.strip() or not self.method.strip():
            raise ValueError("calculation_id and method are required")
        if not self.outputs:
            raise ValueError("at least one calculation output is required")
        if not self.assumptions or any(not item.strip() for item in self.assumptions):
            raise ValueError("explicit non-empty assumptions are required")
        if not self.formulae:
            raise ValueError("at least one formula provenance record is required")
        if not self.software_version.strip():
            raise ValueError("software_version is required")
