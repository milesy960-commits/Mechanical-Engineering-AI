import unittest

from mechcalc.machine_elements.shaft_geometry import (
    ShaftGeometrySegment,
    create_stepped_shaft_geometry,
)


class TestSteppedShaftGeometry(unittest.TestCase):
    def setUp(self):
        self.geometry = create_stepped_shaft_geometry([
            ShaftGeometrySegment(0.0, 0.5, 0.04),
            ShaftGeometrySegment(0.5, 1.5, 0.03),
            ShaftGeometrySegment(1.5, 2.0, 0.025),
        ])

    def test_local_diameter_inside_each_segment(self):
        self.assertAlmostEqual(self.geometry.diameter_at(0.25), 0.04)
        self.assertAlmostEqual(self.geometry.diameter_at(1.0), 0.03)
        self.assertAlmostEqual(self.geometry.diameter_at(1.75), 0.025)

    def test_shoulder_boundary_respects_left_and_right_side(self):
        self.assertAlmostEqual(self.geometry.diameter_at(0.5, "left"), 0.04)
        self.assertAlmostEqual(self.geometry.diameter_at(0.5, "right"), 0.03)
        self.assertAlmostEqual(self.geometry.diameter_at(1.5, "left"), 0.03)
        self.assertAlmostEqual(self.geometry.diameter_at(1.5, "right"), 0.025)

    def test_endpoints_are_defined(self):
        self.assertAlmostEqual(self.geometry.diameter_at(0.0, "left"), 0.04)
        self.assertAlmostEqual(self.geometry.diameter_at(2.0, "right"), 0.025)

    def test_rejects_gap_and_overlap(self):
        with self.assertRaises(ValueError):
            create_stepped_shaft_geometry([
                ShaftGeometrySegment(0.0, 0.5, 0.04),
                ShaftGeometrySegment(0.6, 1.0, 0.03),
            ])
        with self.assertRaises(ValueError):
            create_stepped_shaft_geometry([
                ShaftGeometrySegment(0.0, 0.6, 0.04),
                ShaftGeometrySegment(0.5, 1.0, 0.03),
            ])

    def test_rejects_invalid_segment_dimensions(self):
        with self.assertRaises(ValueError):
            create_stepped_shaft_geometry([
                ShaftGeometrySegment(0.1, 1.0, 0.03)
            ])
        with self.assertRaises(ValueError):
            create_stepped_shaft_geometry([
                ShaftGeometrySegment(0.0, 1.0, 0.0)
            ])

    def test_rejects_invalid_query(self):
        with self.assertRaises(ValueError):
            self.geometry.diameter_at(2.1)
        with self.assertRaises(ValueError):
            self.geometry.diameter_at(1.0, "middle")


if __name__ == "__main__":
    unittest.main()
