"""Validate a shaft package without loading CAD or third-party modules."""
import argparse
import json
import math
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
    for group in ("segments", "slots"):
        for i, row in enumerate(data[group]):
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
        require(b-a > slot["width_mm"], path+"width_mm", "slot too short")
        require(slot["depth_mm"] < radius and
                (radius-slot["depth_mm"])**2 + (slot["width_mm"]/2)**2 < radius**2,
                path+"depth_mm", "invalid floor")
    for letter, ref in data["datums"].items():
        require(ref.endswith(".axis") and ref[:-5] in bounds, "/datums/"+letter, "unknown axis")
    for i, tol in enumerate(data["gtol"]):
        if tol["kind"] != "cylindricity" or "datum" in tol:
            require(all(k in data["datums"] for k in tol.get("datum", "").split("-")),
                    f"/gtol/{i}/datum", "unknown datum")
    for i, view in enumerate(data["views"]["sections"]):
        require(view["slot"] in {s["id"] for s in data["slots"]},
                f"/views/sections/{i}/slot", "unknown slot")
    faces = {"remaining"}
    for segment in bounds:
        faces.update((segment+".cylinder", segment+".end"))
    for slot in data["slots"]:
        faces.update((slot["id"]+".sides", slot["id"]+".floor"))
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
