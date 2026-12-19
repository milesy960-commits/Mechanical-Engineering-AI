import unittest

from mechcalc.transmission.powertrain import calculate_transmission_chain, shaft_state_from_power_speed
from mechcalc.transmission.reporting import render_transmission_report


class TestTransmissionReporting(unittest.TestCase):
    def test_report_contains_shaft_and_loss_tables(self):
        initial = shaft_state_from_power_speed(6.0, 1440.0)
        result = calculate_transmission_chain(initial, [(3.0, 0.97), (4.0, 0.96)])
        report = render_transmission_report(result, "Test Report")
        self.assertIn("# Test Report", report)
        self.assertIn("Shaft states", report)
        self.assertIn("Stage loss breakdown", report)
        self.assertIn("Total power loss", report)
        self.assertIn("After stage 2", report)


if __name__ == "__main__":
    unittest.main()
