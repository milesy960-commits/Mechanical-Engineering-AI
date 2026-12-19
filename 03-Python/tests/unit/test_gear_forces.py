import math
import unittest

from mechcalc.transmission.gear_forces import calculate_spur_gear_mesh_forces


class TestSpurGearForces(unittest.TestCase):
    def test_standard_twenty_degree_spur_gear(self):
        result = calculate_spur_gear_mesh_forces(100.0, 0.2, 20.0)
        self.assertAlmostEqual(result.tangential_force_n, 1000.0, places=10)
        self.assertAlmostEqual(result.radial_force_n, 1000.0 * math.tan(math.radians(20)), places=10)
        self.assertAlmostEqual(result.normal_force_n, 1000.0 / math.cos(math.radians(20)), places=10)
        self.assertEqual(result.axial_force_n, 0.0)

    def test_rejects_invalid_values(self):
        with self.assertRaises(ValueError):
            calculate_spur_gear_mesh_forces(0.0, 0.2, 20.0)
        with self.assertRaises(ValueError):
            calculate_spur_gear_mesh_forces(100.0, 0.0, 20.0)
        with self.assertRaises(ValueError):
            calculate_spur_gear_mesh_forces(100.0, 0.2, 90.0)
        with self.assertRaises(ValueError):
            calculate_spur_gear_mesh_forces(float("nan"), 0.2, 20.0)


if __name__ == "__main__":
    unittest.main()
