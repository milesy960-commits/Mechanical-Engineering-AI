import math
import unittest

from mechcalc.machine_elements.shaft_strength import (
    calculate_solid_circular_shaft_nominal_stress,
)


class TestSolidShaftNominalStress(unittest.TestCase):
    def test_bending_and_torsion_hand_calculation(self):
        result = calculate_solid_circular_shaft_nominal_stress(
            0.02, 100.0, 50.0
        )
        self.assertAlmostEqual(
            result.bending_stress_pa, 32.0 * 100.0 / (math.pi * 0.02**3)
        )
        self.assertAlmostEqual(
            result.torsional_shear_stress_pa,
            16.0 * 50.0 / (math.pi * 0.02**3)
        )
        self.assertAlmostEqual(
            result.von_mises_stress_pa,
            math.sqrt(result.bending_stress_pa**2
                      + 3.0 * result.torsional_shear_stress_pa**2)
        )

    def test_axial_stress_sign_and_conservative_combination(self):
        tension = calculate_solid_circular_shaft_nominal_stress(
            0.02, 10.0, 0.0, 1000.0
        )
        compression = calculate_solid_circular_shaft_nominal_stress(
            0.02, 10.0, 0.0, -1000.0
        )
        self.assertGreater(tension.axial_stress_pa, 0.0)
        self.assertLess(compression.axial_stress_pa, 0.0)
        self.assertAlmostEqual(
            tension.maximum_absolute_normal_stress_pa,
            compression.maximum_absolute_normal_stress_pa
        )

    def test_pure_axial_case(self):
        result = calculate_solid_circular_shaft_nominal_stress(
            0.01, 0.0, 0.0, 500.0
        )
        expected = 500.0 / (math.pi * 0.01**2 / 4.0)
        self.assertAlmostEqual(result.axial_stress_pa, expected)
        self.assertAlmostEqual(result.von_mises_stress_pa, expected)
        self.assertAlmostEqual(result.maximum_shear_stress_pa, expected / 2.0)

    def test_pure_torsion_case(self):
        result = calculate_solid_circular_shaft_nominal_stress(
            0.02, 0.0, 100.0
        )
        self.assertEqual(result.bending_stress_pa, 0.0)
        self.assertAlmostEqual(
            result.maximum_shear_stress_pa,
            result.torsional_shear_stress_pa
        )

    def test_rejects_non_positive_diameter_and_negative_magnitudes(self):
        with self.assertRaises(ValueError):
            calculate_solid_circular_shaft_nominal_stress(0.0, 1.0, 1.0)
        with self.assertRaises(ValueError):
            calculate_solid_circular_shaft_nominal_stress(0.02, -1.0, 1.0)
        with self.assertRaises(ValueError):
            calculate_solid_circular_shaft_nominal_stress(0.02, 1.0, -1.0)

    def test_rejects_non_finite_values(self):
        with self.assertRaises(ValueError):
            calculate_solid_circular_shaft_nominal_stress(
                float("nan"), 1.0, 1.0
            )
        with self.assertRaises(ValueError):
            calculate_solid_circular_shaft_nominal_stress(
                0.02, 1.0, float("inf")
            )


if __name__ == "__main__":
    unittest.main()
