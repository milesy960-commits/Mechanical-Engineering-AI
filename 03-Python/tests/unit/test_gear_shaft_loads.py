import math
import unittest

from mechcalc.machine_elements.gear_shaft_loads import map_spur_gear_forces_to_shaft
from mechcalc.machine_elements.shaft_statics import calculate_simply_supported_shaft
from mechcalc.transmission.gear_forces import calculate_spur_gear_mesh_forces


class TestGearShaftLoadMapping(unittest.TestCase):
    def setUp(self):
        self.forces = calculate_spur_gear_mesh_forces(100.0, 0.2, 20.0)

    def test_zero_degree_frame(self):
        mapped = map_spur_gear_forces_to_shaft(
            self.forces, 0.45, 0.0, 1, 1
        )
        self.assertAlmostEqual(mapped.force_y_n, self.forces.radial_force_n)
        self.assertAlmostEqual(mapped.force_z_n, self.forces.tangential_force_n)
        self.assertEqual(mapped.as_point_load().x_m, 0.45)

    def test_ninety_degree_frame(self):
        mapped = map_spur_gear_forces_to_shaft(
            self.forces, 0.3, 90.0, 1, 1
        )
        self.assertAlmostEqual(mapped.force_y_n, -self.forces.tangential_force_n)
        self.assertAlmostEqual(mapped.force_z_n, self.forces.radial_force_n)

    def test_reverse_both_force_directions(self):
        positive = map_spur_gear_forces_to_shaft(
            self.forces, 0.3, 27.0, 1, 1
        )
        negative = map_spur_gear_forces_to_shaft(
            self.forces, 0.3, 27.0, -1, -1
        )
        self.assertAlmostEqual(negative.force_y_n, -positive.force_y_n)
        self.assertAlmostEqual(negative.force_z_n, -positive.force_z_n)

    def test_force_resultant_is_invariant_under_frame_rotation(self):
        mapped = map_spur_gear_forces_to_shaft(
            self.forces, 0.3, 37.0, 1, -1
        )
        resultant = math.hypot(mapped.force_y_n, mapped.force_z_n)
        expected = math.hypot(
            self.forces.radial_force_n, self.forces.tangential_force_n
        )
        self.assertAlmostEqual(resultant, expected)

    def test_mapped_gear_load_can_feed_shaft_statics(self):
        mapped = map_spur_gear_forces_to_shaft(
            self.forces, 1.0, 0.0, 1, 1
        )
        shaft = calculate_simply_supported_shaft(
            2.0, loads=[mapped.as_point_load()]
        )
        self.assertAlmostEqual(
            shaft.reactions.reaction_a_y_n, -mapped.force_y_n / 2.0
        )
        self.assertAlmostEqual(
            shaft.reactions.reaction_b_z_n, -mapped.force_z_n / 2.0
        )
        expected_midspan_moment = math.hypot(
            mapped.force_y_n, mapped.force_z_n
        ) / 2.0
        self.assertAlmostEqual(
            shaft.moment_at(1.0).resultant_moment_nm,
            expected_midspan_moment
        )

    def test_requires_explicit_direction_signs(self):
        with self.assertRaises(ValueError):
            map_spur_gear_forces_to_shaft(self.forces, 0.3, 0.0, 0, 1)
        with self.assertRaises(ValueError):
            map_spur_gear_forces_to_shaft(self.forces, 0.3, 0.0, 1, -2)

    def test_rejects_non_finite_position_and_angle(self):
        with self.assertRaises(ValueError):
            map_spur_gear_forces_to_shaft(self.forces, float("nan"), 0.0, 1, 1)
        with self.assertRaises(ValueError):
            map_spur_gear_forces_to_shaft(self.forces, 0.3, float("inf"), 1, 1)


if __name__ == "__main__":
    unittest.main()
