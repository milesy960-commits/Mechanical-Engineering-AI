"""Resolve annotation references against one verified B2 run."""
import json
import re
import sys
from pathlib import Path

folder = Path(sys.argv[1]).resolve()
run = folder / "runs" / sys.argv[2]
if run.resolve() != run or run.parent != folder / "runs":
    raise ValueError("Redirected model run")


def read(path):
    return json.loads(path.read_text("utf-8-sig"))


part = read(folder/"part.json")
original = read(run/"part.json")
for field in (original.keys() | part.keys()) - {
        "dimension_tolerances", "fits", "datums", "gtol", "roughness_um", "technical", "sources"}:
    if original.get(field) != part.get(field):
        raise ValueError(f"/{field}: stale views")
views = run/"views"
if not read(run/"volume.json")["passes"] or not (views/"views.SLDDRW").is_file():
    raise ValueError("Need verified model and views")
plan = read(views/"plan.json")
ids = {s["id"]: "D"+str(i) for i,s in enumerate(part["segments"],1)}
limits = part["fits"] + part.get("dimension_tolerances", [])
for item in limits:
    key = item["dimension"]
    if key.endswith(".cylinder"):
        item["dimension"] = ids[key.split(".")[0]]
    if item["dimension"] not in plan["expected"]:
        raise ValueError(key)
plan.update(ids=ids, limits=limits, **{k: part[k] for k in
    ("datums","gtol","roughness_um","technical")})
for name, keys in [
        ("limits", [l["dimension"] for l in limits]),
        ("gtol", [g["target"] for g in part["gtol"]])]:
    if len(keys)!=len(set(keys)):
        raise ValueError(f"Ambiguous {name}: {keys}")
for key in [*part["roughness_um"], *(g["target"] for g in part["gtol"])]:
    if key=="remaining":
        continue
    ref=key.split(".")[0]
    if ref in ids:
        if key.endswith(".end") and ids[ref]=="D"+str(len(ids)):
            raise ValueError(f"Unsupported terminal shoulder: {key}")
    elif ref not in [cut["id"] for cut in plan["cuts"]]:
        raise ValueError(f"Missing section: {key}")
# A technical sentence repeating a finish cannot override a face specification.
for i, text in enumerate(part["technical"]):
    for raw in re.findall(r"键槽两侧\s*Ra\s*([0-9.]+)", text):
        for slot in part["slots"]:
            face = slot["id"]+".sides"
            if part["roughness_um"].get(face) != float(raw):
                raise ValueError(f"/technical/{i} conflicts with /roughness_um/{face}")
complete = "--complete" in sys.argv
if complete:
    from completion import prepare
    prepare(part,plan,read(run/"native/readback.json"))
out = run/("final" if complete else "annotations")
out.mkdir()
(out/"plan.json").write_text(json.dumps(plan, indent=2), "utf8")
