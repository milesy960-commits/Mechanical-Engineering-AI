import unittest

from mechcalc.machine_elements.shaft_theoretical_stress_concentration import (
    select_shaft_shoulder_theoretical_stress_concentration,
    select_transverse_hole_theoretical_stress_concentration,
)


class TestTheoreticalShaftStressConcentration(unittest.TestCase):
    def test_shoulder_bending_table_3_2_exact_cell(self):
        result = select_shaft_shoulder_theoretical_stress_concentration(
            "bending", 0.10, 1.50
        )
        self.assertEqual(result.alpha, 1.96)
        self.assertEqual(result.table_id, "附表3-2")
        self.assertEqual(result.status, "theoretical_not_fatigue_effective")

    def test_shoulder_torsion_table_3_2_exact_cell(self):
        result = select_shaft_shoulder_theoretical_stress_concentration(
            "torsion", 0.20, 1.10
        )
        self.assertEqual(result.alpha, 1.26)

    def test_shoulder_ratio_greater_than_two_uses_explicit_table_column(self):
        result = select_shaft_shoulder_theoretical_stress_concentration(
            "bending", 0.04, 2.5
        )
        self.assertEqual(result.alpha, 2.83)

    def test_transverse_hole_bending_and_torsion(self):
        bending = select_transverse_hole_theoretical_stress_concentration(
            "bending", 0.10
        )
        torsion = select_transverse_hole_theoretical_stress_concentration(
            "torsion", 0.10
        )
        self.assertEqual(bending.alpha, 2.25)
        self.assertEqual(torsion.alpha, 1.66)
        self.assertEqual(bending.table_id, "附表3-3")

    def test_rejects_non_tabulated_ratios_and_modes(self):
        with self.assertRaises(ValueError):
            select_shaft_shoulder_theoretical_stress_concentration(
                "bending", 0.12, 1.50
            )
        with self.assertRaises(ValueError):
            select_shaft_shoulder_theoretical_stress_concentration(
                "bending", 0.10, 1.40
            )
        with self.assertRaises(ValueError):
            select_transverse_hole_theoretical_stress_concentration(
                "axial", 0.10
            )


if __name__ == "__main__":
    unittest.main()
