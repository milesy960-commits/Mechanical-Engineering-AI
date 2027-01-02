"""Validate a shaft package without loading CAD or third-party modules."""
import argparse
import json
import math
import re
import sys
from pathlib import Path, PureWindowsPath


def require(condition, path, message):
    if not condition:
        raise ValueError(f"{path or '/'}: {message}")


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "/" + key, "duplicate JSON key")
        result[key] = value
    return result


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)


def check(value, rule, path=""):
    """Only the schema keywords used in part.schema.json are supported."""
    if "anyOf" in rule:
        for option in rule["anyOf"]:
            try:
                check(value, option, path)
                return
            except ValueError:
                pass
        raise ValueError(path + ": unsupported variant")
    kind = rule.get("type")
    if kind:
        types = {"object": (dict,), "array": (list,), "string": (str,),
                 "boolean": (bool,), "number": (float, int)}
        require(type(value) in types[kind], path, "expected " + kind)
    if "enum" in rule:
        require(value in rule["enum"], path, "invalid value")
    if isinstance(value, dict):
        fields = rule.get("properties", {})
        for key in rule.get("required", []):
            require(key in value, path + "/" + key, "missing")
        for key, item in value.items():
            sub = fields.get(key, rule.get("additionalProperties", True))
            child = path + "/" + key
            require(sub is not False, child, "unknown field")
            if sub is not True:
                check(item, sub, child)
    elif isinstance(value, list):
        require(len(value) >= rule.get("minItems", 0), path, "too few items")
        for i, item in enumerate(value):
            check(item, rule["items"], f"{path}/{i}")
    elif isinstance(value, str):
        require(len(value.strip()) >= rule.get("minLength", 0), path, "blank")
    elif type(value) in (int, float):
        require(math.isfinite(value) and value > rule.get("exclusiveMinimum", -math.inf),
                path, "invalid number")
    if "if" in rule:
        try:
            check(value, rule["if"], path)
        except ValueError:
            check(value, rule["else"], path)
        else:
            check(value, rule["then"], path)


def numbers(value, path=""):
    if isinstance(value, dict):
        for key, item in value.items():
            yield from numbers(item, path + "/" + key)
    elif isinstance(value, list):
        for i, item in enumerate(value):
            yield from numbers(item, f"{path}/{i}")
    elif type(value) in (int, float):
        yield path


def evidence(root, name, field, base=None):
    win = PureWindowsPath(name)
    target = ((base or root) / Path(*win.parts)).resolve()
    require(not win.anchor and ":" not in name and target.is_relative_to(root),
            field, "path outside part directory")
    require(target.is_file() and target.stat().st_size, field, "missing or empty evidence")
    return target


def check_holes(data, bounds, total):
    # Axial blind bores. Check the mouth and every intersected step.
    for i, hole in enumerate(data["holes"]):
        p = f"/holes/{i}/"
        side = hole["end"]
        require(side in ("left", "right"), p+"end", "unknown end")
        center = hole["location_yz_mm"]
        require(len(center) == 2, p+"location_yz_mm", "expected Y,Z")
        for other in data["holes"][:i]:
            require(side != other["end"] or center != other["location_yz_mm"],
                    p+"location_yz_mm", "coincident holes")
        tapped = hole["kind"] == "threaded"
        diameter = "tap_drill_mm" if tapped else "diameter_mm"
        depth = "drill_total_depth_mm" if tapped else "depth_mm"
        require(hole[diameter] > 0, p+diameter, "invalid diameter")
        reach = math.hypot(*center) + hole[diameter]/2
        if tapped:
            match = re.fullmatch(r"M([0-9]+(?:[.][0-9]+)?)", hole["thread"])
            require(match and float(match[1]) >= hole[diameter], p+"thread", "invalid metric thread")
            require(0 < hole["thread_depth_mm"] <= hole[depth], p+"thread_depth_mm", "outside drill")
        mouth = math.hypot(*center) + (float(match[1]) if tapped else hole[diameter])/2
        edge = next(iter(bounds.values())) if side == "left" else list(bounds.values())[-1]
        trim = max((c["distance_mm"] for c in data["finishes"]["chamfers"] if c["end"] == side), default=0)
        require(mouth <= edge[2]-trim, p+"location_yz_mm", "outside end face")
        available = total
        for start, stop, radius in bounds.values():
            distance = start if side == "left" else total-stop
            if reach > radius:
                available = min(available, distance)
            if tapped and mouth > radius:
                require(hole["thread_depth_mm"] <= distance, p+"thread_depth_mm", "thread breaks out")
        require(0 < hole[depth] <= available, p+depth, "exceeds available length")


def check_refs(data, bounds):
    slots = {s["id"]: s for s in data["slots"]}
    holes = {h["id"] for h in data["holes"]}
    cylinders = {k+".cylinder" for k in bounds}
    stations = {k+suffix: v[n] for k,v in bounds.items()
                for n,suffix in enumerate((".start", ".end"))}
    steps = list(bounds)
    shoulders = {a+".end" for a,b in zip(steps, steps[1:]) if bounds[a][2] != bounds[b][2]}
    ends = shoulders | {steps[0]+".start", steps[-1]+".end"}
    targets = {"symmetry": slots, "axial_runout": ends,
               "cylindricity": cylinders, "circular_runout": cylinders}
    for i, row in enumerate(data["gtol"]):
        require(row["kind"] in targets, f"/gtol/{i}/kind", "unsupported tolerance")
        require(row["target"] in targets[row["kind"]], f"/gtol/{i}/target", "wrong or missing target")
    # Union physical stations, including the two aliases of each shoulder.
    parent = {x: x for x in stations.values()}

    def root(x):
        while parent[x] != x:
            x = parent[x]
        return x

    for i, row in enumerate(data["axial_chain"]):
        for key in ("start", "end"):
            require(row[key] in stations, f"/axial_chain/{i}/{key}", "unknown boundary")
        require(stations[row["start"]] < stations[row["end"]], f"/axial_chain/{i}/end", "reversed span")
        if not row.get("reference", False):
            a, b = root(stations[row["start"]]), root(stations[row["end"]])
            require(a != b, f"/axial_chain/{i}/end", "duplicate or closed dimension chain")
            parent[a] = b
    options = {"length","width","diameter_minus_depth","gap_to_end","start_from_segment"}
    for i, ref in enumerate(data["slot_dimensions"]):
        key, _, kind = ref.partition(".")
        require(key in slots and kind in options, f"/slot_dimensions/{i}", "unknown slot dimension")
    used = {x["dimension"] for x in data["fits"]}
    for i, row in enumerate(data.get("dimension_tolerances", [])):
        ref = row["dimension"]
        require(ref in data["slot_dimensions"] and ref not in used,
                f"/dimension_tolerances/{i}/dimension", "unknown or repeated dimension")
        require(row["upper"] > row["lower"], f"/dimension_tolerances/{i}/upper", "invalid limits")
        used.add(ref)
    for i, fit in enumerate(data["fits"]):
        require(fit["dimension"] in cylinders or fit["dimension"] in data["slot_dimensions"],
                f"/fits/{i}/dimension", "unknown fit dimension")
    views = data["views"]
    require(views["main"] == "front", "/views/main", "unsupported projection")
    require(views["end"] in ("left","right"), "/views/end", "unknown end")
    labels = set(data["datums"])
    for i, row in enumerate(views["sections"]):
        key = row["slot"]
        require(key in slots, f"/views/sections/{i}/slot", "unknown slot")
        require(row["station"] == "straight_midpoint", f"/views/sections/{i}/station", "unknown station")
        require(row["label"] not in labels, f"/views/sections/{i}/label", "duplicate label")
        labels.add(row["label"])
    for i, ref in enumerate(views["details"]):
        require(ref in shoulders, f"/views/details/{i}", "unknown shoulder")
    for i, ref in enumerate(views["breakouts"]):
        require(ref in holes, f"/views/breakouts/{i}", "unknown hole")
    for i, key in enumerate(data.get("layout", {}).get("lower_first", [])):
        require(key in bounds, f"/layout/lower_first/{i}", "unknown segment")
    faces = {name:name.split(".")[0] for name in cylinders | ends}
    for key, slot in slots.items():
        faces.update({key+suffix:slot["segment"] for suffix in (".sides",".floor")})
    for i, target in enumerate(data.get("layout", {}).get("targets", [])):
        require(faces.get(target["face"]) == target["segment"], f"/layout/targets/{i}/face", "unresolved face")
    return set(faces) | {"remaining"}


def validate(directory):
    root = directory.resolve()
    data = load(evidence(root, "part.json", "/part.json"))
    check(data, load(Path(__file__).with_name("part.schema.json")))
    if data["validation_mode"] == "design":
        require(not data["material"].startswith(("未指定", "待定", "未知")), "/material", "unspecified")
    for key in ("attachments", "calculation_evidence"):
        for i, name in enumerate(data.get(key, [])):
            evidence(root, name, f"/{key}/{i}")
    if "layout" in data:
        for key in ("shaft", "features"):
            evidence(root, data["layout"][key], "/layout/" + key, root / "drawing-02")
    if "trace" in data:
        evidence(root, data["trace"]["features"]["base"], "/trace/features/base")

    ids = set()
    for group in ("segments", "slots", "holes"):
        for i, row in enumerate(data[group]):
            require(re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", row["id"]), f"/{group}/{i}/id", "invalid ID")
            require(row["id"] not in ids, f"/{group}/{i}/id", "duplicate ID")
            ids.add(row["id"])
    bounds = {}
    end = 0
    for i, segment in enumerate(data["segments"]):
        start = end
        end += segment["length_mm"]
        bounds[segment["id"]] = (start, end, segment["diameter_mm"] / 2)
        for key, expected in (("start_x_mm", start), ("end_x_mm", end), ("index", i+1)):
            require(segment.get(key, expected) == expected, f"/segments/{i}/{key}", "inconsistent segment")
    for i, slot in enumerate(data["slots"]):
        path = f"/slots/{i}/"
        require(slot["segment"] in bounds, path+"segment", "unknown segment")
        lo, hi, radius = bounds[slot["segment"]]
        a, b = slot["start_x_mm"], slot["end_x_mm"]
        require(lo <= a < hi, path+"start_x_mm", "outside segment")
        require(a < b <= hi, path+"end_x_mm", "crosses shoulder")
        if slot["form"] == "C":
            require(a == 0, path+"start_x_mm", "C slot must open at left end")
        require(b-a > slot["width_mm"], path+"width_mm", "slot too short")
        require(slot["depth_mm"] < radius and
                (radius-slot["depth_mm"])**2 + (slot["width_mm"]/2)**2 < radius**2,
                path+"depth_mm", "invalid floor")
        for prior in data["slots"][:i]:
            if prior["segment"] != slot["segment"]:
                continue
            left, right = prior["start_x_mm"], prior["end_x_mm"]
            require((a,b) != (left,right), path+"start_x_mm", "duplicate slot")
            if (a,b) != (left,right):
                require(min(b,right) <= max(a,left), path+"start_x_mm", "overlapping slots")
    check_holes(data, bounds, end)
    holes = data["holes"]
    for i, hole in enumerate(holes):
        def radius(h):
            return (float(h["thread"][1:]) if h["kind"]=="threaded" else h["diameter_mm"])/2
        for other in holes[:i]:
            if hole["end"]!=other["end"] and sum(h.get("depth_mm",h.get("drill_total_depth_mm")) for h in (hole,other)) < end:
                continue
            distance=math.dist(hole["location_yz_mm"],other["location_yz_mm"])
            require(distance > radius(hole)+radius(other), f"/holes/{i}/location_yz_mm", "intersecting holes")
    faces = check_refs(data, bounds)
    for letter, ref in data["datums"].items():
        require(ref.endswith(".axis") and ref[:-5] in bounds, "/datums/"+letter, "unknown axis")
    for i, tol in enumerate(data["gtol"]):
        if tol["kind"] != "cylindricity" or "datum" in tol:
            require(all(k in data["datums"] for k in tol.get("datum", "").split("-")),
                    f"/gtol/{i}/datum", "unknown datum")
    for face in data["roughness_um"]:
        require(face in faces, "/roughness_um/"+face, "unknown surface")
    targets = data.get("layout", {}).get("targets", [])
    for i, target in enumerate(targets):
        require(target["id"] not in ids, f"/layout/targets/{i}/id", "duplicate ID")
        ids.add(target["id"])
        if target["symbol"] == "Ra":
            require(target.get("face") in data["roughness_um"], f"/layout/targets/{i}/face", "missing Ra")
    for path in numbers(data):
        require(path in data["sources"], "/sources"+path, "missing numeric source")
    return data["id"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    try:
        print("PASS", validate(parser.parse_args().directory))
    except (OSError, ValueError, OverflowError, KeyError) as exc:
        print("ERROR", exc, file=sys.stderr)
        sys.exit(1)
