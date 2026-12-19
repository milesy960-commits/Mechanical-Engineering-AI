import unittest

from mechcalc.machine_elements.couplings import (
    CouplingCatalogEntry,
    calculate_coupling_design_torque,
    check_coupling_selection,
    select_coupling_service_factor,
)


class TestCouplings(unittest.TestCase):
    def _entry(self, rated_torque=1250.0, max_speed=4750.0,
               left_bore=45.0, right_bore=45.0,
               left_length=112.0, right_length=112.0):
        return CouplingCatalogEntry(
            "LX3", "elastic_pin_bush_coupling", "GB/T 5014-2017",
            rated_torque, max_speed, left_bore, left_length,
            right_bore, right_length,
            "Regression fixture from a prior course-design example; not A6 selection data."
        )

    def test_table14_1_service_factor_lookup(self):
        self.assertEqual(
            select_coupling_service_factor(
                "I", "electric_motor_or_turbine"
            ).service_factor_KA,
            1.3
        )
        self.assertEqual(
            select_coupling_service_factor(
                "III", "electric_motor_or_turbine"
            ).service_factor_KA,
            1.7
        )
        self.assertEqual(
            select_coupling_service_factor(
                "VI", "single_cylinder_engine"
            ).service_factor_KA,
            4.0
        )

    def test_design_torque_equation14_1(self):
        self.assertAlmostEqual(
            calculate_coupling_design_torque(278.87, 1.3),
            362.531
        )

    def test_coupling_selection_passes_torque_speed_bore_and_length(self):
        result = check_coupling_selection(
            278.87, 1.3, 131.03, self._entry(),
            45.0, 45.0, 110.0, 110.0
        )
        self.assertAlmostEqual(result.design_torque_nm, 362.531)
        self.assertTrue(result.torque_passes)
        self.assertTrue(result.speed_passes)
        self.assertTrue(result.left_bore_passes)
        self.assertTrue(result.right_bore_passes)
        self.assertTrue(result.left_length_passes)
        self.assertTrue(result.right_length_passes)
        self.assertTrue(result.passes)

    def test_coupling_selection_fails_when_torque_or_speed_exceeds_rating(self):
        torque_fail = check_coupling_selection(
            1000.0, 1.5, 131.03, self._entry(),
            45.0, 45.0, 110.0, 110.0
        )
        speed_fail = check_coupling_selection(
            278.87, 1.3, 5000.0, self._entry(),
            45.0, 45.0, 110.0, 110.0
        )
        self.assertFalse(torque_fail.torque_passes)
        self.assertFalse(torque_fail.passes)
        self.assertFalse(speed_fail.speed_passes)
        self.assertFalse(speed_fail.passes)

    def test_coupling_selection_fails_on_bore_mismatch_or_shaft_extension(self):
        bore_fail = check_coupling_selection(
            278.87, 1.3, 131.03, self._entry(),
            40.0, 45.0, 110.0, 110.0
        )
        length_fail = check_coupling_selection(
            278.87, 1.3, 131.03, self._entry(left_length=100.0),
            45.0, 45.0, 110.0, 110.0
        )
        self.assertFalse(bore_fail.left_bore_passes)
        self.assertFalse(bore_fail.passes)
        self.assertFalse(length_fail.left_length_passes)
        self.assertFalse(length_fail.passes)

    def test_rejects_invalid_table_category_or_torque(self):
        with self.assertRaises(ValueError):
            select_coupling_service_factor("VII", "electric_motor_or_turbine")
        with self.assertRaises(ValueError):
            calculate_coupling_design_torque(0.0, 1.3)


if __name__ == "__main__":
    unittest.main()
