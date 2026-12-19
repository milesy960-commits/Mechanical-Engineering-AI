import json
import math
import unittest

from mechcalc.machine_elements.shaft_geometry import (
    ShaftGeometrySegment,
    create_stepped_shaft_geometry,
)
from mechcalc.machine_elements.shaft_cad_parameters import (
    build_shaft_cad_parameter_payload,
    shaft_cad_payload_to_dict,
)


class TestShaftCadParameterBridge(unittest.TestCase):
    def test_converts_calculation_geometry_to_mm_and_revolve_profile(self):
        geometry = create_stepped_shaft_geometry([
            ShaftGeometrySegment(0.0, 0.03, 0.025),
            ShaftGeometrySegment(0.03, 0.065, 0.03),
            ShaftGeometrySegment(0.065, 0.115, 0.04),
            ShaftGeometrySegment(0.115, 0.15, 0.03),
            ShaftGeometrySegment(0.15, 0.18, 0.025),
        ])
        payload = build_shaft_cad_parameter_payload(geometry)
        self.assertEqual(payload.units, "mm")
        self.assertEqual(payload.axis, "X")
        self.assertEqual(payload.total_length_mm, 180.0)
        expected_volume = math.pi / 4.0 * (25**2 * 60 + 30**2 * 70 + 40**2 * 50)
        self.assertAlmostEqual(payload.analytic_volume_mm3, expected_volume, places=5)
        self.assertEqual(payload.max_diameter_mm, 40.0)
        self.assertEqual([s.diameter_mm for s in payload.segments],
                         [25.0, 30.0, 40.0, 30.0, 25.0])
        self.assertEqual([s.length_mm for s in payload.segments],
                         [30.0, 35.0, 50.0, 35.0, 30.0])
        self.assertEqual(payload.revolve_profile_points_mm[0], (0.0, 0.0))
        self.assertEqual(payload.revolve_profile_points_mm[-1], (0.0, 0.0))
        self.assertEqual(payload.release_status,
                         "geometry_only_not_for_manufacturing_release")

    def test_payload_is_json_serializable_and_has_explicit_unresolved_items(self):
        geometry = create_stepped_shaft_geometry([
            ShaftGeometrySegment(0.0, 0.1, 0.02),
            ShaftGeometrySegment(0.1, 0.2, 0.03),
        ])
        payload = build_shaft_cad_parameter_payload(geometry)
        data = shaft_cad_payload_to_dict(payload)
        encoded = json.dumps(data)
        self.assertIn('"units": "mm"', encoded)
        self.assertIn("fits_and_tolerances", data["unresolved_manufacturing_details"])
        self.assertEqual(data["segments"][1]["start_x_mm"], 100.0)
        self.assertGreater(data["analytic_volume_mm3"], 0.0)

    def test_rejects_wrong_geometry_type(self):
        with self.assertRaises(TypeError):
            build_shaft_cad_parameter_payload(object())

    def test_rejects_empty_geometry_container(self):
        from mechcalc.machine_elements.shaft_geometry import SteppedShaftGeometry
        with self.assertRaises(ValueError):
            build_shaft_cad_parameter_payload(SteppedShaftGeometry(()))


if __name__ == "__main__":
    unittest.main()
