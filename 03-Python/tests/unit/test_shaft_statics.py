import math
import unittest

from mechcalc.machine_elements.shaft_statics import (
    TransversePointLoad,
    calculate_simply_supported_shaft,
)


class TestShaftStatics(unittest.TestCase):
    def test_center_load_equal_reactions(self):
        result = calculate_simply_supported_shaft(
            1.0, [TransversePointLoad(0.5, force_y_n=-1000.0)]
        )
        self.assertAlmostEqual(result.reactions.reaction_a_y_n, 500.0)
        self.assertAlmostEqual(result.reactions.reaction_b_y_n, 500.0)
        self.assertAlmostEqual(result.moment_at(0.5).moment_z_nm, 500.0)

    def test_off_center_load_reactions(self):
        result = calculate_simply_supported_shaft(
            2.0, [TransversePointLoad(0.5, force_y_n=-1000.0)]
        )
        self.assertAlmostEqual(result.reactions.reaction_a_y_n, 750.0)
        self.assertAlmostEqual(result.reactions.reaction_b_y_n, 250.0)
        self.assertAlmostEqual(result.moment_at(0.5).moment_z_nm, 375.0)

    def test_two_plane_loads_resultant_moment(self):
        result = calculate_simply_supported_shaft(
            2.0,
            [
                TransversePointLoad(1.0, force_y_n=-300.0, force_z_n=-400.0)
            ],
        )
        moment = result.moment_at(1.0)
        self.assertAlmostEqual(moment.moment_z_nm, 150.0)
        self.assertAlmostEqual(moment.moment_y_nm, 200.0)
        self.assertAlmostEqual(moment.resultant_moment_nm, 250.0)

    def test_equilibrium_with_multiple_loads(self):
        result = calculate_simply_supported_shaft(
            3.0,
            [
                TransversePointLoad(0.5, -200.0, -100.0),
                TransversePointLoad(2.0, -400.0, -300.0),
            ],
        )
        ry = result.reactions.reaction_a_y_n + result.reactions.reaction_b_y_n
        rz = result.reactions.reaction_a_z_n + result.reactions.reaction_b_z_n
        self.assertAlmostEqual(ry, 600.0)
        self.assertAlmostEqual(rz, 400.0)

    def test_rejects_out_of_span_load_and_section(self):
        with self.assertRaises(ValueError):
            calculate_simply_supported_shaft(1.0, [TransversePointLoad(1.1, -100.0)])
        valid = calculate_simply_supported_shaft(1.0, [TransversePointLoad(0.5, -100.0)])
        with self.assertRaises(ValueError):
            valid.moment_at(1.1)

    def test_rejects_non_finite_input(self):
        with self.assertRaises(ValueError):
            calculate_simply_supported_shaft(
                1.0, [TransversePointLoad(0.5, float("nan"), 0.0)]
            )


if __name__ == "__main__":
    unittest.main()
