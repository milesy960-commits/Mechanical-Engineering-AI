import unittest

from mechcalc.machine_elements.shaft_torsion import (
    AppliedShaftTorque,
    calculate_shaft_torque_distribution,
)


class TestShaftTorqueDistribution(unittest.TestCase):
    def test_two_end_torques_produce_constant_internal_torque(self):
        result = calculate_shaft_torque_distribution(
            1.0,
            [AppliedShaftTorque(0.0, 120.0), AppliedShaftTorque(1.0, -120.0)],
        )
        self.assertAlmostEqual(result.torque_at(0.5), -120.0)
        self.assertAlmostEqual(result.torque_at(1.0, "left"), -120.0)
        self.assertAlmostEqual(result.torque_at(1.0, "right"), 0.0)

    def test_intermediate_torque_changes_internal_torque(self):
        result = calculate_shaft_torque_distribution(
            2.0,
            [
                AppliedShaftTorque(0.0, 100.0),
                AppliedShaftTorque(1.0, -40.0),
                AppliedShaftTorque(2.0, -60.0),
            ],
        )
        self.assertAlmostEqual(result.torque_at(0.5), -100.0)
        self.assertAlmostEqual(result.torque_at(1.0, "left"), -100.0)
        self.assertAlmostEqual(result.torque_at(1.0, "right"), -60.0)
        self.assertAlmostEqual(result.torque_at(1.5), -60.0)
        self.assertAlmostEqual(result.torque_at(2.0, "right"), 0.0)

    def test_diagram_contains_left_and_right_torque_jumps(self):
        result = calculate_shaft_torque_distribution(
            1.0,
            [AppliedShaftTorque(0.0, 50.0), AppliedShaftTorque(1.0, -50.0)],
        )
        points = result.diagram_points()
        self.assertEqual(len(points), 4)
        self.assertEqual(points[0].side, "left")
        self.assertAlmostEqual(points[1].internal_torque_nm, -50.0)

    def test_rejects_unbalanced_torques(self):
        with self.assertRaises(ValueError):
            calculate_shaft_torque_distribution(
                1.0,
                [AppliedShaftTorque(0.0, 100.0), AppliedShaftTorque(1.0, -90.0)],
            )

    def test_rejects_invalid_station_or_torque(self):
        with self.assertRaises(ValueError):
            calculate_shaft_torque_distribution(
                1.0,
                [AppliedShaftTorque(-0.1, 100.0), AppliedShaftTorque(1.0, -100.0)],
            )
        with self.assertRaises(ValueError):
            calculate_shaft_torque_distribution(
                1.0,
                [AppliedShaftTorque(0.0, float("inf")), AppliedShaftTorque(1.0, 0.0)],
            )

    def test_rejects_invalid_length_and_empty_loads(self):
        with self.assertRaises(ValueError):
            calculate_shaft_torque_distribution(0.0, [AppliedShaftTorque(0.0, 0.0)])
        with self.assertRaises(ValueError):
            calculate_shaft_torque_distribution(1.0, [])


if __name__ == "__main__":
    unittest.main()
