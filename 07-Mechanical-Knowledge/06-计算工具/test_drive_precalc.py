import unittest

from drive_precalc import calculate_work_machine


class TestDrivePrecalc(unittest.TestCase):
    def test_a6_nominal_inputs(self):
        r = calculate_work_machine(1.5, 2.3, 270.0)
        self.assertAlmostEqual(r.useful_power_kw, 3.45, places=9)
        self.assertAlmostEqual(r.drum_speed_rpm, 162.697, places=2)
        self.assertAlmostEqual(r.useful_drum_torque_nm, 202.5, places=9)
        self.assertIsNone(r.required_shaft_power_kw)
        self.assertIsNone(r.required_shaft_torque_nm)

    def test_efficiency_adjustment(self):
        r = calculate_work_machine(1.5, 2.3, 270.0, 0.9)
        self.assertAlmostEqual(r.required_shaft_power_kw, 3.45 / 0.9, places=9)
        self.assertAlmostEqual(r.required_shaft_torque_nm, 202.5 / 0.9, places=9)

    def test_invalid_efficiency_rejected(self):
        with self.assertRaises(ValueError):
            calculate_work_machine(1.5, 2.3, 270.0, 0.0)

    def test_invalid_geometry_rejected(self):
        with self.assertRaises(ValueError):
            calculate_work_machine(1.5, 2.3, 0.0)


if __name__ == "__main__":
    unittest.main()
