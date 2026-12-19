import unittest

from mechcalc.machine_elements.shaft_fatigue_pipeline import (
    evaluate_shaft_fatigue_pipeline,
)


class TestShaftFatiguePipeline(unittest.TestCase):
    def _inputs(self):
        return dict(
            material_grade="45",
            heat_treatment="normalizing",
            blank_diameter_mm=80.0,
            bending_stress_amplitude_mpa=50.0,
            bending_mean_stress_mpa=10.0,
            torsional_stress_amplitude_mpa=20.0,
            torsional_mean_stress_mpa=5.0,
            effective_bending_notch_factor=1.2,
            effective_torsion_notch_factor=1.2,
            bending_size_factor=0.9,
            torsion_size_factor=0.9,
            bending_surface_quality_factor=0.9,
            torsion_surface_quality_factor=0.9,
            surface_strengthening_factor=1.0,
            bending_mean_stress_sensitivity=0.2,
            torsion_mean_stress_sensitivity=0.1,
            required_safety_factor=1.5,
        )

    def test_pipeline_connects_table15_1_K_factors_and_safety_check(self):
        result = evaluate_shaft_fatigue_pipeline(**self._inputs())
        self.assertEqual(result.material_limits.material_grade, "45")
        self.assertEqual(result.material_limits.bending_fatigue_limit_mpa, 255)
        self.assertAlmostEqual(
            result.influence_factors.combined_bending_factor_K_sigma,
            (1.2 / 0.9 + 1 / 0.9 - 1)
        )
        self.assertTrue(result.fatigue_check.passes)

    def test_numerical_pass_does_not_release_without_human_review(self):
        result = evaluate_shaft_fatigue_pipeline(**self._inputs())
        self.assertTrue(result.fatigue_check.passes)
        self.assertFalse(result.engineering_inputs_reviewed)
        self.assertFalse(result.engineering_release_eligible)
        self.assertIn("not eligible", result.release_note)

    def test_reviewed_passing_inputs_set_release_eligibility_flag(self):
        result = evaluate_shaft_fatigue_pipeline(
            **self._inputs(), engineering_inputs_reviewed=True
        )
        self.assertTrue(result.fatigue_check.passes)
        self.assertTrue(result.engineering_release_eligible)

    def test_failed_numeric_check_is_not_release_eligible(self):
        inputs = self._inputs()
        inputs["bending_stress_amplitude_mpa"] = 1000.0
        result = evaluate_shaft_fatigue_pipeline(
            **inputs, engineering_inputs_reviewed=True
        )
        self.assertFalse(result.fatigue_check.passes)
        self.assertFalse(result.engineering_release_eligible)

    def test_review_attestation_must_be_boolean(self):
        with self.assertRaises(ValueError):
            evaluate_shaft_fatigue_pipeline(
                **self._inputs(), engineering_inputs_reviewed="yes"
            )


if __name__ == "__main__":
    unittest.main()
