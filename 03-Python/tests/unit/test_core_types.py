import unittest

from mechcalc.core.provenance import (
    FormulaProvenance,
    SourceReference,
    VerificationStatus,
)
from mechcalc.core.results import CalculationResult
from mechcalc.core.units import Quantity


class TestCoreTypes(unittest.TestCase):
    def test_quantity_unit_conversion(self):
        self.assertAlmostEqual(Quantity(2500.0, "mm").to("m").value, 2.5)
        self.assertAlmostEqual(Quantity(2.0, "kN").to("N").value, 2000.0)
        self.assertAlmostEqual(Quantity(1.5, "kW").to("W").value, 1500.0)

    def test_quantity_rejects_incompatible_units(self):
        with self.assertRaises(ValueError):
            Quantity(10.0, "N").to("mm")

    def test_quantity_rejects_unknown_or_non_finite(self):
        with self.assertRaises(ValueError):
            Quantity(1.0, "inch")
        with self.assertRaises(ValueError):
            Quantity(float("nan"), "N")

    def test_formula_provenance_requires_source_and_applicability(self):
        source = SourceReference(
            "BK-CD6", "机械设计课程设计", "第6版", "第2章", "p.35", 42, "式(2-3)"
        )
        formula = FormulaProvenance(
            "CD6-2-3", "P=T*n/9550", "电机/工作机功率换算近似式",
            (source,), VerificationStatus.FORMULA_CHECKED
        )
        self.assertEqual(formula.sources[0].pdf_page, 42)

    def test_source_rejects_invalid_pdf_page(self):
        with self.assertRaises(ValueError):
            SourceReference("BK", "Book", pdf_page=0)

    def test_calculation_result_requires_traceable_formula(self):
        source = SourceReference("BK", "Book", printed_page="10", pdf_page=10)
        formula = FormulaProvenance("F-1", "F=ma", "经典力学适用", (source,))
        result = CalculationResult(
            "CALC-001", "demo", {"m": Quantity(2, "kg")},
            {"F": Quantity(10, "N")}, ("忽略空气阻力",), (formula,), "0.1.0"
        )
        self.assertEqual(result.outputs["F"].unit, "N")
        with self.assertRaises(ValueError):
            CalculationResult(
                "CALC-002", "demo", {}, {"F": Quantity(10, "N")},
                (), (formula,), "0.1.0"
            )


if __name__ == "__main__":
    unittest.main()
