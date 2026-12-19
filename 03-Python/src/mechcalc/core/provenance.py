"""Source and verification metadata for engineering formulas."""
from dataclasses import dataclass
from enum import Enum


class VerificationStatus(str, Enum):
    UNVERIFIED = "unverified"
    OCR_CHECKED = "ocr_checked"
    FORMULA_CHECKED = "formula_checked"
    BENCHMARKED = "benchmarked"
    PROJECT_VALIDATED = "project_validated"


@dataclass(frozen=True)
class SourceReference:
    source_id: str
    title: str
    edition: str | None = None
    chapter: str | None = None
    printed_page: str | None = None
    pdf_page: int | None = None
    table_or_formula: str | None = None

    def __post_init__(self) -> None:
        if not self.source_id.strip() or not self.title.strip():
            raise ValueError("source_id and title are required")
        if self.pdf_page is not None and self.pdf_page < 1:
            raise ValueError("pdf_page is 1-based and must be >= 1")


@dataclass(frozen=True)
class FormulaProvenance:
    formula_id: str
    equation: str
    applicability: str
    sources: tuple[SourceReference, ...]
    status: VerificationStatus = VerificationStatus.UNVERIFIED

    def __post_init__(self) -> None:
        if not self.formula_id.strip() or not self.equation.strip():
            raise ValueError("formula_id and equation are required")
        if not self.applicability.strip():
            raise ValueError("applicability must be stated")
        if not self.sources:
            raise ValueError("at least one traceable source is required")
