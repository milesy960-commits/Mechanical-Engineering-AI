"""Map spur-gear mesh force magnitudes into an explicit shaft coordinate frame.

Coordinate convention:
- Shaft axis is +x.
- Transverse coordinates are +y and +z.
- radial_angle_deg is measured from +y toward +z.
- The positive tangential basis is the radial basis rotated +90 degrees
  in the y-z plane: (-sin(theta), cos(theta)).
- Direction signs must be supplied by the designer from the actual free-body
  diagram; this module never guesses which side of the mesh is loaded.

Only standard external spur gears are covered by the upstream force model.
"""
from dataclasses import dataclass
from math import cos, isfinite, radians, sin

from mechcalc.machine_elements.shaft_statics import TransversePointLoad
from mechcalc.transmission.gear_forces import SpurGearMeshForces


@dataclass(frozen=True)
class GearShaftLoad:
    x_m: float
    radial_angle_deg: float
    radial_direction_sign: int
    tangential_direction_sign: int
    force_y_n: float
    force_z_n: float

    def as_point_load(self) -> TransversePointLoad:
        """Return the equivalent transverse point load for shaft statics."""
        return TransversePointLoad(self.x_m, self.force_y_n, self.force_z_n)


def map_spur_gear_forces_to_shaft(
    forces: SpurGearMeshForces,
    x_m: float,
    radial_angle_deg: float,
    radial_direction_sign: int,
    tangential_direction_sign: int,
) -> GearShaftLoad:
    """Project radial/tangential spur-gear forces into shaft y-z coordinates.

    Direction signs are each +1 or -1 and must be selected from the gear
    free-body diagram. No automatic rotation, mesh-side or torque-direction
    inference is performed.
    """
    if not isfinite(x_m):
        raise ValueError("x_m must be finite")
    if not isfinite(radial_angle_deg):
        raise ValueError("radial_angle_deg must be finite")
    if radial_direction_sign not in (-1, 1):
        raise ValueError("radial_direction_sign must be -1 or +1")
    if tangential_direction_sign not in (-1, 1):
        raise ValueError("tangential_direction_sign must be -1 or +1")
    for name, value in (
        ("radial_force_n", forces.radial_force_n),
        ("tangential_force_n", forces.tangential_force_n),
    ):
        if not isfinite(value) or value < 0:
            raise ValueError(f"{name} must be finite and >= 0")

    theta = radians(radial_angle_deg)
    radial_y, radial_z = cos(theta), sin(theta)
    tangent_y, tangent_z = -sin(theta), cos(theta)
    fy = (
        radial_direction_sign * forces.radial_force_n * radial_y
        + tangential_direction_sign * forces.tangential_force_n * tangent_y
    )
    fz = (
        radial_direction_sign * forces.radial_force_n * radial_z
        + tangential_direction_sign * forces.tangential_force_n * tangent_z
    )
    return GearShaftLoad(
        x_m, radial_angle_deg, radial_direction_sign,
        tangential_direction_sign, fy, fz
    )
