import math
import unittest

from mechcalc.transmission.powertrain import (
    ShaftState,
    calculate_work_machine,
    calculate_transmission_chain,
    shaft_state_from_power_speed,
    split_two_stage_expanded_ratio,
    transmit_through_stage,
)


class TestPowertrain(unittest.TestCase):
    def test_work_machine_state(self):
        result = calculate_work_machine(1500.0, 2.3, 0.270)
        self.assertAlmostEqual(result.useful_power_kw, 3.45, places=10)
        self.assertAlmostEqual(result.working_speed_rpm, 60 * 2.3 / (math.pi * 0.270), places=10)
        self.assertAlmostEqual(result.useful_torque_nm, 202.5, places=10)

    def test_stage_power_speed_torque(self):
        source = shaft_state_from_power_speed(5.0, 1500.0)
        result = transmit_through_stage(source, ratio=4.0, efficiency=0.96)
        self.assertAlmostEqual(result.output_state.power_kw, 4.8, places=10)
        self.assertAlmostEqual(result.output_state.speed_rpm, 375.0, places=10)
        self.assertAlmostEqual(result.output_state.torque_nm, 9550 * 4.8 / 375, places=10)
        self.assertAlmostEqual(
            result.output_state.torque_nm,
            source.torque_nm * 4.0 * 0.96,
            places=8,
        )

    def test_two_stage_ratio_closes(self):
        result = split_two_stage_expanded_ratio(10.0, 1.35)
        self.assertAlmostEqual(result.high_speed_ratio * result.low_speed_ratio, 10.0)
        self.assertGreater(result.high_speed_ratio, 1.0)
        self.assertGreater(result.low_speed_ratio, 1.0)

    def test_two_stage_chain_outputs_each_shaft(self):
        source = shaft_state_from_power_speed(6.0, 1440.0)
        result = calculate_transmission_chain(source, [(3.0, 0.97), (4.0, 0.96)])
        self.assertEqual(len(result.shaft_states), 3)
        self.assertAlmostEqual(result.total_ratio, 12.0, places=10)
        self.assertAlmostEqual(result.total_efficiency, 0.97 * 0.96, places=10)
        self.assertAlmostEqual(result.shaft_states[-1].speed_rpm, 120.0, places=10)
        self.assertAlmostEqual(result.shaft_states[-1].power_kw, 6.0 * 0.97 * 0.96, places=10)
        self.assertAlmostEqual(result.stage_results[0].power_loss_kw, 6.0 * (1 - 0.97), places=10)
        self.assertAlmostEqual(result.total_power_loss_kw, 6.0 - 6.0 * 0.97 * 0.96, places=10)

    def test_rejects_empty_transmission_chain(self):
        with self.assertRaises(ValueError):
            calculate_transmission_chain(shaft_state_from_power_speed(6.0, 1440.0), [])

    def test_rejects_invalid_efficiency(self):
        with self.assertRaises(ValueError):
            transmit_through_stage(ShaftState(5.0, 1500.0, 31.833), 4.0, 1.01)

    def test_rejects_non_finite_inputs(self):
        with self.assertRaises(ValueError):
            calculate_work_machine(float("nan"), 2.3, 0.270)
        with self.assertRaises(ValueError):
            shaft_state_from_power_speed(5.0, float("inf"))

    def test_rejects_non_finite_efficiency(self):
        source = shaft_state_from_power_speed(5.0, 1500.0)
        with self.assertRaises(ValueError):
            transmit_through_stage(source, 4.0, float("nan"))

    def test_rejects_invalid_ratio(self):
        with self.assertRaises(ValueError):
            split_two_stage_expanded_ratio(1.0, 1.35)


if __name__ == "__main__":
    unittest.main()
