"""Compare native reopen records, keeping both repeated diameters and repeated GTOL values."""
from pathlib import Path
import re
import sys
import json

here = Path(__file__).resolve().parent
drawing = here.parents[1]


def inspect(folder):
    log = (folder/"run.log").read_text(encoding="utf-8-sig")
    if "GEOMETRY END REOPEN failures=0" not in log:
        raise ValueError("No verified reopen")
    result = {}
    for label, pattern in (
        ("dimensions", r"^Dimension (\S+)=([\d.]+) mm"),
        ("frames", r"^GEOMETRY PASS FRAME_VALUE (\S+) (\S+ [\d.]+)"),
        ("datums", r"^GEOMETRY PASS DATUM (\S+) (\S+) ")):
        rows = re.findall(pattern, log, re.M)
        if not rows or len(dict(rows)) != len(rows):
            raise ValueError("Missing or duplicate " + label)
        result[label] = dict(rows)
    for ext, header in (("dwg", b"AC10"), ("pdf", b"%PDF-"), ("png", b"\x89PNG")):
        with (folder/("D002-15-1."+ext)).open("rb") as stream:
            if not stream.read(len(header)) == header:
                raise ValueError(ext)
    if (folder/"D002-15-1.SLDDRW").stat().st_size==0:
        raise ValueError("Empty native drawing")
    return result


baseline = inspect(drawing/"review-13/final-B")
for arg in sys.argv[1:]:
    run = drawing/arg
    actual = inspect(run)
    log = (run/"run.log").read_text(encoding="utf-8-sig").split("GEOMETRY BEGIN REOPEN")[-1]
    plan = json.loads((drawing/"leader-plan.json").read_text(encoding="utf-8-sig"))
    params = json.loads((drawing/"drawing-parameters.json").read_text(encoding="utf-8-sig"))
    values = {r["feature"]: str(r["value"]) for r in params["surface_roughness"]}
    for target in plan["targets"]:
        if target["symbol"] != "Ra":
            continue
        name = target["id"]
        value = values[target["feature"]] if "feature" in target else target["roughness"]
        for tag, expected in (("GB_RA", "expected=Ra"+value), ("LANDING", "visible=True attached=True"),
                              ("RA_OUTSIDE", None)):
            hits = [s for s in log.splitlines() if s.startswith(f"GEOMETRY PASS {tag} {name} ")]
            if len(hits)!=1 or (expected and not hits[0].endswith(expected)):
                raise ValueError((arg, tag, name, hits))
            if target.get("feature"):
                print(arg, hits[0])
    if list(map(len, (actual["dimensions"],actual["frames"],actual["datums"]))) != [23,7,4]:
        raise ValueError("Incomplete baseline")
    reference = (drawing/"review-13/final-B/run.log").read_text(encoding="utf-8-sig")
    for tag in ("TECH_CONTENT","HOLE_NOTE","GENERAL_FINISH","BREAKOUT_DIM","FLOOR_CENTER A-A-floor","FLOOR_CENTER B-B-floor"):
        if "GEOMETRY PASS "+tag not in log:
            raise ValueError(tag)
    for label, pattern in (
        ("Ra", r"^GEOMETRY PASS GB_RA (\S+) .*expected=(\S+)"),
        ("landing",r"^GEOMETRY PASS LANDING (\S+) .*? tip_mm=([0-9.,]+)"),
        ("datum",r"^GEOMETRY PASS DATUM (\S+) .*? base_mm=([0-9.,]+)")):
        before,after=[dict(re.findall(pattern,s,re.M)) for s in (reference,log)]
        if not before or before.keys()!=after.keys() or (label=="Ra" and before!=after):
            raise ValueError((label,before,after))
        print(arg,label,len(after),"changes",{k:(v,after[k]) for k,v in before.items() if v!=after[k]})
    for obj in ("Axial","Cyl-D7"):
        pattern = rf"^GEOMETRY PASS LANDING {obj} .*? tip_mm=([0-9.,]+)"
        tips = re.findall(pattern,log,re.M)
        if len(tips)!=1 or tips!=re.findall(pattern,reference,re.M):
            raise ValueError(("Landing changed",obj,tips))
        if f"GEOMETRY PASS GB_NORMAL {obj} " not in log:
            raise ValueError("Missing normal check for "+obj)
        print(arg,obj,"normal, original landing",tips[0])
    if actual != baseline:
        raise ValueError(f"{arg} differs from baseline: {actual}")
    print(arg, "matches baseline", {k: len(v) for k, v in actual.items()})
print(json.dumps(baseline, indent=2))
