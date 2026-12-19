import unittest

from mechcalc.machine_elements.shaft_mean_stress import (
    approximate_torsional_phi_from_bending,
    build_shaft_mean_stress_sensitivity,
    calculate_bending_mean_stress_sensitivity_phi,
    calculate_torsional_mean_stress_sensitivity_phi,
)


class TestShaftMeanStressSensitivity(unittest.TestCase):
    def test_bending_phi_sigma_equation_3_6(self):
        self.assertAlmostEqual(
            calculate_bending_mean_stress_sensitivity_phi(300.0, 500.0),
            0.2
        )

    def test_torsion_phi_tau_equation_3_15(self):
        self.assertAlmostEqual(
            calculate_torsional_mean_stress_sensitivity_phi(150.0, 250.0),
            0.2
        )

    def test_textbook_phi_tau_half_phi_sigma_requires_opt_in(self):
        with self.assertRaises(ValueError):
            approximate_torsional_phi_from_bending(0.2)
        self.assertAlmostEqual(
            approximate_torsional_phi_from_bending(
                0.2, use_textbook_approximation=True
            ),
            0.1
        )

    def test_build_sensitivity_from_direct_bending_and_torsion_data(self):
        result = build_shaft_mean_stress_sensitivity(
            300.0, 500.0,
            torsional_fatigue_limit_mpa=150.0,
            tau_0_mpa=250.0,
        )
        self.assertAlmostEqual(result.bending_phi_sigma, 0.2)
        self.assertAlmostEqual(result.torsion_phi_tau, 0.2)
        self.assertEqual(result.torsion_source, "direct_eq_3_15")

    def test_build_sensitivity_with_explicit_textbook_torsion_approximation(self):
        result = build_shaft_mean_stress_sensitivity(
            300.0, 500.0,
            use_textbook_torsion_approximation=True,
        )
        self.assertAlmostEqual(result.torsion_phi_tau, 0.1)
        self.assertEqual(result.torsion_source, "textbook_approximation_0.5_phi_sigma")

    def test_rejects_partial_or_conflicting_torsion_data(self):
        with self.assertRaises(ValueError):
            build_shaft_mean_stress_sensitivity(
                300.0, 500.0, torsional_fatigue_limit_mpa=150.0
            )
        with self.assertRaises(ValueError):
            build_shaft_mean_stress_sensitivity(
                300.0, 500.0,
                torsional_fatigue_limit_mpa=150.0, tau_0_mpa=250.0,
                use_textbook_torsion_approximation=True
            )

    def test_rejects_invalid_material_parameters(self):
        with self.assertRaises(ValueError):
            calculate_bending_mean_stress_sensitivity_phi(100.0, 300.0)
        with self.assertRaises(ValueError):
            calculate_torsional_mean_stress_sensitivity_phi(100.0, 300.0)


if __name__ == "__main__":
    unittest.main()
