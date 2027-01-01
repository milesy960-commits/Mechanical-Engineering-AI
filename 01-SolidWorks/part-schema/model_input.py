"""Translate one validated part into the shared revolve and feature inputs."""
import json
import sys
from pathlib import Path
from validate_part import require, validate


def prepare(folder, run_id):
    import re
    require(re.fullmatch(r"[a-zA-Z0-9_-]+", run_id), "/runs", "invalid run ID")
    validate(folder)
    source = folder / "part.json"
    part = json.loads(source.read_text("utf-8-sig"))
    stations, profile, indices = [], [[0, 0]], {}
    x = 0
    for i, segment in enumerate(part["segments"], 1):
        y = segment["diameter_mm"] / 2
        end = x + segment["length_mm"]
        stations.append(dict(start_x_mm=x, end_x_mm=end, diameter_mm=2*y))
        profile.extend([[x, y], [end, y]])
        indices[segment["id"]] = i
        x = end
    profile.extend([[x, 0], [0, 0]])
    base = dict(total_length_mm=x, segments=stations, revolve_profile_points_mm=profile)
    slots = []
    for i, slot in enumerate(part["slots"]):
        require(slot["direction"] == "+Y", f"/slots/{i}/direction", "unsupported orientation")
        slots.append(dict(slot, segment=indices[slot["segment"]]))
    holes = part["holes"]
    require(not holes or (sorted(h["kind"] for h in holes) == ["pin", "threaded"]
            and all(h["end"] == "left" for h in holes)), "/holes", "unsupported hole pattern")
    for i, hole in enumerate(holes):
        if hole["kind"] == "pin":
            for key in ("diameter_upper_mm", "diameter_lower_mm"):
                require(key in hole, f"/holes/{i}/{key}", "pin tolerance required")
    shoulders = {row["end_x_mm"] for row in stations[:-1]}
    for i, edge in enumerate(part["finishes"]["fillets"]):
        require(edge["x_mm"] in shoulders, f"/finishes/fillets/{i}/x_mm", "missing shoulder")
    for i, edge in enumerate(part["finishes"]["chamfers"]):
        require(edge["angle_deg"] == 45, f"/finishes/chamfers/{i}/angle_deg", "requires 45 degrees")
    features = dict(base="profile.json", keyways=slots, keyway_radial_direction_yz=[1, 0],
                    left_end_holes=holes, shoulder_fillets=part["finishes"]["fillets"],
                    end_chamfers=part["finishes"]["chamfers"])
    runs = folder / "runs"
    require(runs.resolve() == runs, "/runs", "redirected directory")
    directory = runs / run_id
    directory.mkdir(parents=True, exist_ok=False)
    for name, data in (("profile", base), ("features", features), ("part", part)):
        (directory / (name + ".json")).write_text(json.dumps(data, indent=2), "utf8")


if __name__ == "__main__":
    prepare(Path(sys.argv[1]).resolve(), sys.argv[2])
