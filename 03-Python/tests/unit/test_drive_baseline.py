import math
import unittest

from mechcalc.machine_elements.drive_baseline import (
    calculate_belt_conveyor_operating_point,
    calculate_required_motor_power,
    calculate_total_transmission_ratio,
    calculate_transmission_efficiency,
    evaluate_drive_ratio_candidate,
)


class TestDriveBaseline(unittest.TestCase):
    def test_A6_belt_conveyor_operating_point(self):
        result = calculate_belt_conveyor_operating_point(
            1500.0, 2.3, 270.0, 0.96
        )
        self.assertAlmostEqual(result.useful_power_kw, 3.45)
        self.assertAlmostEqual(result.drum_speed_rpm, 60.0 * 2.3 / (math.pi * 0.270), places=10)
        self.assertAlmostEqual(result.useful_drum_torque_nm, 202.5)
        self.assertAlmostEqual(result.required_drum_input_power_kw, 3.59375)
        self.assertAlmostEqual(result.required_drum_input_torque_nm, 210.9375)
        torque_from_power = 9550.0 * result.required_drum_input_power_kw / result.drum_speed_rpm
        self.assertAlmostEqual(torque_from_power, result.required_drum_input_torque_nm, places=1)

    def test_required_motor_power_includes_work_machine_and_drive_efficiency(self):
        power = calculate_required_motor_power(3.45, 0.96, 0.85)
        self.assertAlmostEqual(power, 3.45 / (0.96 * 0.85))

    def test_total_transmission_ratio(self):
        ratio = calculate_total_transmission_ratio(1440.0, 162.69171960504855)
        self.assertAlmostEqual(ratio, 1440.0 / 162.69171960504855)

    def test_component_efficiency_product_and_motor_power(self):
        result = calculate_transmission_efficiency(
            belt_efficiency=0.95,
            gear_efficiency_per_stage=0.97,
            gear_stage_count=2,
            bearing_efficiency_per_pair=0.99,
            bearing_pair_count=3,
            coupling_efficiency=0.98,
            coupling_count=1,
        )
        self.assertAlmostEqual(result.transmission_efficiency, 0.8499604803920999)
        motor_power = calculate_required_motor_power(
            5.0, 0.95, result.transmission_efficiency
        )
        self.assertAlmostEqual(motor_power, 6.192238364198846, places=9)

    def test_transmission_efficiency_rejects_invalid_counts_and_efficiencies(self):
        with self.assertRaises(ValueError):
            calculate_transmission_efficiency(0.96, 0.98, -1, 0.99, 3, 0.99, 1)
        with self.assertRaises(ValueError):
            calculate_transmission_efficiency(1.1, 0.98, 2, 0.99, 3, 0.99, 1)

    def test_A6_candidate_motor_belt_and_two_stage_gear_ratio_meets_speed_tolerance(self):
        result = evaluate_drive_ratio_candidate(
            motor_speed_rpm=1440.0,
            target_working_speed_rpm=60.0 * 2.3 / (math.pi * 0.270),
            belt_ratio=2.0,
            first_gear_ratio=2.1,
            second_gear_ratio=2.1,
            allowable_speed_deviation_percent=5.0,
        )
        self.assertAlmostEqual(result.total_ratio, 8.82)
        self.assertAlmostEqual(result.actual_working_speed_rpm, 163.2653061224, places=6)
        self.assertAlmostEqual(result.speed_deviation_percent, 0.3526, places=3)
        self.assertTrue(result.speed_tolerance_passes)

    def test_drive_ratio_candidate_fails_when_speed_error_exceeds_limit(self):
        result = evaluate_drive_ratio_candidate(
            1440.0, 162.691719605, 2.5, 2.2, 2.2, 5.0
        )
        self.assertFalse(result.speed_tolerance_passes)

    def test_rejects_invalid_force_speed_diameter_and_efficiency(self):
        with self.assertRaises(ValueError):
            calculate_belt_conveyor_operating_point(0, 2.3, 270, 0.96)
        with self.assertRaises(ValueError):
            calculate_belt_conveyor_operating_point(1500, 2.3, 270, 1.2)
        with self.assertRaises(ValueError):
            calculate_required_motor_power(3.45, 0.96, 0.0)


if __name__ == "__main__":
    unittest.main()
