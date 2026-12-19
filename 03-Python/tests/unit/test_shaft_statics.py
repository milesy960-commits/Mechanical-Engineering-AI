import math
import unittest

from mechcalc.machine_elements.shaft_statics import (
    AppliedBendingCouple,
    TransversePointLoad,
    UniformDistributedLoad,
    calculate_simply_supported_shaft,
)


class TestShaftStatics(unittest.TestCase):
    def test_center_load_equal_reactions(self):
        result = calculate_simply_supported_shaft(
            1.0, [TransversePointLoad(0.5, force_y_n=-1000.0)]
        )
        self.assertAlmostEqual(result.reactions.reaction_a_y_n, 500.0)
        self.assertAlmostEqual(result.reactions.reaction_b_y_n, 500.0)
        self.assertAlmostEqual(result.moment_at(0.5).moment_z_nm, 250.0)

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
        # A load outside the supports is a valid overhung load.
        calculate_simply_supported_shaft(1.0, [TransversePointLoad(1.1, -100.0)])
        valid = calculate_simply_supported_shaft(1.0, [TransversePointLoad(0.5, -100.0)])
        with self.assertRaises(ValueError):
            valid.moment_at(1.1)

    def test_shear_jump_at_point_load(self):
        result = calculate_simply_supported_shaft(
            2.0, [TransversePointLoad(1.0, force_y_n=-1000.0)]
        )
        left = result.shear_at(1.0, "left")
        right = result.shear_at(1.0, "right")
        self.assertAlmostEqual(left.shear_y_n, 500.0)
        self.assertAlmostEqual(right.shear_y_n, -500.0)

    def test_diagram_has_left_and_right_load_stations(self):
        result = calculate_simply_supported_shaft(
            2.0, [TransversePointLoad(0.5, -200.0), TransversePointLoad(1.5, -400.0)]
        )
        points = result.diagram_points()
        self.assertEqual(
            [(p.x_m, p.side) for p in points],
            [(0.0, "left"), (0.0, "right"),
             (0.5, "left"), (0.5, "right"),
             (1.5, "left"), (1.5, "right"),
             (2.0, "left"), (2.0, "right")]
        )

    def test_rejects_invalid_shear_side(self):
        result = calculate_simply_supported_shaft(
            1.0, [TransversePointLoad(0.5, -100.0)]
        )
        with self.assertRaises(ValueError):
            result.shear_at(0.5, "middle")

    def test_right_overhung_load_reactions_and_support_moment(self):
        result = calculate_simply_supported_shaft(
            2.0, [TransversePointLoad(2.5, force_y_n=-1000.0)]
        )
        self.assertAlmostEqual(result.reactions.reaction_a_y_n, -250.0)
        self.assertAlmostEqual(result.reactions.reaction_b_y_n, 1250.0)
        self.assertAlmostEqual(result.moment_at(2.0).moment_z_nm, -500.0)
        self.assertAlmostEqual(result.moment_at(2.5).moment_z_nm, 0.0)

    def test_left_overhung_load_reactions_and_moment(self):
        result = calculate_simply_supported_shaft(
            2.0, [TransversePointLoad(-0.5, force_y_n=-800.0)]
        )
        self.assertAlmostEqual(result.reactions.reaction_a_y_n, 1000.0)
        self.assertAlmostEqual(result.reactions.reaction_b_y_n, -200.0)
        self.assertAlmostEqual(result.moment_at(0.0).moment_z_nm, -400.0)
        self.assertAlmostEqual(result.moment_at(-0.5).moment_z_nm, 0.0)

    def test_diagram_extent_includes_overhang(self):
        result = calculate_simply_supported_shaft(
            2.0,
            [TransversePointLoad(-0.5, -100.0), TransversePointLoad(2.5, -100.0)]
        )
        points = result.diagram_points()
        self.assertEqual(points[0].x_m, -0.5)
        self.assertEqual(points[-1].x_m, 2.5)
        self.assertAlmostEqual(result.shear_at(-0.5, "left").shear_y_n, 0.0)
        self.assertAlmostEqual(result.shear_at(-0.5, "right").shear_y_n, -100.0)

    def test_uniform_load_over_full_span(self):
        result = calculate_simply_supported_shaft(
            2.0,
            distributed_loads=[UniformDistributedLoad(0.0, 2.0, force_y_n_per_m=-1000.0)],
        )
        self.assertAlmostEqual(result.reactions.reaction_a_y_n, 1000.0)
        self.assertAlmostEqual(result.reactions.reaction_b_y_n, 1000.0)
        self.assertAlmostEqual(result.shear_at(1.0).shear_y_n, 0.0)
        self.assertAlmostEqual(result.moment_at(1.0).moment_z_nm, 500.0)

    def test_partial_uniform_load(self):
        result = calculate_simply_supported_shaft(
            2.0,
            distributed_loads=[UniformDistributedLoad(0.5, 1.5, force_y_n_per_m=-200.0)],
        )
        self.assertAlmostEqual(result.reactions.reaction_a_y_n, 50.0)
        self.assertAlmostEqual(result.reactions.reaction_b_y_n, 150.0)
        self.assertAlmostEqual(result.shear_at(1.0).shear_y_n, -50.0)
        self.assertAlmostEqual(result.moment_at(1.0).moment_z_nm, 25.0)

    def test_applied_couple_reactions_and_moment_jump(self):
        result = calculate_simply_supported_shaft(
            2.0,
            applied_couples=[AppliedBendingCouple(1.0, moment_z_nm=200.0)],
        )
        self.assertAlmostEqual(result.reactions.reaction_a_y_n, 100.0)
        self.assertAlmostEqual(result.reactions.reaction_b_y_n, -100.0)
        self.assertAlmostEqual(result.moment_at(1.0, "left").moment_z_nm, 100.0)
        self.assertAlmostEqual(result.moment_at(1.0, "right").moment_z_nm, -100.0)
        self.assertAlmostEqual(result.moment_at(2.0).moment_z_nm, 0.0)

    def test_combined_point_distributed_and_couple_loads(self):
        result = calculate_simply_supported_shaft(
            2.0,
            loads=[TransversePointLoad(0.5, force_y_n=-100.0)],
            distributed_loads=[UniformDistributedLoad(1.0, 2.0, force_z_n_per_m=-50.0)],
            applied_couples=[AppliedBendingCouple(1.5, moment_y_nm=20.0)],
        )
        self.assertAlmostEqual(
            result.reactions.reaction_a_y_n + result.reactions.reaction_b_y_n, 100.0
        )
        self.assertAlmostEqual(
            result.reactions.reaction_a_z_n + result.reactions.reaction_b_z_n, 50.0
        )
        self.assertTrue(math.isfinite(result.moment_at(1.5).resultant_moment_nm))

    def test_rejects_invalid_distributed_load_and_couple(self):
        with self.assertRaises(ValueError):
            calculate_simply_supported_shaft(
                1.0, distributed_loads=[UniformDistributedLoad(0.5, 0.5, -100.0)]
            )
        with self.assertRaises(ValueError):
            calculate_simply_supported_shaft(
                1.0, applied_couples=[AppliedBendingCouple(float("inf"), 0.0, 0.0)]
            )

    def test_rejects_non_finite_input(self):
        with self.assertRaises(ValueError):
            calculate_simply_supported_shaft(
                1.0, [TransversePointLoad(0.5, float("nan"), 0.0)]
            )


if __name__ == "__main__":
    unittest.main()
