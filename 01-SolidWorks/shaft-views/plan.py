"""Derive model stations, native dimension targets and non-overlapping axial rows."""
import json
import sys
from pathlib import Path

folder = Path(sys.argv[1]).resolve()
run = folder / "runs" / sys.argv[2]
if run.resolve() != run or run.parent != folder / "runs":
    raise ValueError("Redirected model run")


def read(path):
    return json.loads(path.read_text("utf-8-sig"))


part = read(folder/"part.json")
if read(run/"part.json") != part or not read(run/"volume.json")["passes"]:
    raise ValueError("Model run stale or unverified")
if not (run/"native/FeaturedShaft-native.SLDPRT").is_file():
    raise ValueError("Missing native model")
sheet = part["sheet"]
if (sheet["template"], sheet["projection"], sheet["scale"]) != ("A2-landscape","first_angle","1:1"):
    raise ValueError("Unsupported sheet")
views = part["views"]
if views["main"]!="front" or views["end"] not in ("left","right"):
    raise ValueError("Unsupported orientation")
stations, by_id, expected, segments = {}, {}, {}, []
x = 0
for i, s in enumerate(part["segments"], 1):
    start, x = x, x + s["length_mm"]
    stations[s["id"]+".start"], stations[s["id"]+".end"] = start, x
    row = [start, x, s["diameter_mm"]]
    by_id[s["id"]] = row
    segments.append([v/1000 for v in row])
    expected["D"+str(i)] = row[2]
chain, lanes = [], []
for i, dim in enumerate(part["axial_chain"], 1):
    lo, hi = (stations[dim[k]] for k in ("start","end"))
    expected["A"+str(i)] = hi-lo
    chain.append([lo/1000, hi/1000, 0, int(dim.get("reference", False))])
for row in sorted(chain,key=lambda r:r[1]-r[0]):
    lane = next((k for k, spans in enumerate(lanes)
                 if all(row[0]>=b or row[1]<=a for a,b in spans)),len(lanes))
    if lane == len(lanes):
        lanes.append([])
    lanes[lane].append(row[:2])
    row[2] = .016 + lane*.014
slots = []
for i, s in enumerate(part["slots"],1):
    lo, hi, diameter = by_id[s["segment"]]
    left, right, width = s["start_x_mm"], s["end_x_mm"], s["width_mm"]
    dims = [k.split(".")[1] for k in part["slot_dimensions"] if k.split(".")[0]==s["id"]]
    sections = [r for r in views["sections"] if r["slot"]==s["id"]]
    if len(sections)>1 or (not sections and {"width","diameter_minus_depth"}.intersection(dims)):
        raise ValueError("Expected a unique section for cross-sectional dimensions")
    label = sections[0]["label"] if sections else ""
    opened = s["form"]=="C"
    mid = (left + (0 if opened else width/2) + right-width/2)/2
    values = dict(length=right-left, gap_to_end=hi-right, start_from_segment=left-lo,
                  width=width, diameter_minus_depth=diameter-s["depth_mm"])
    for key in dims:
        expected[s["id"]+"."+key] = values[key]
    slots.append(dict(id=s["id"], index=i, label=label, station=mid/1000,
        left=left/1000, right=right/1000, width=width/1000, depth=s["depth_mm"]/1000,
        diameter=diameter/1000, lo=lo/1000, hi=hi/1000, opened=opened, dims=dims))
# Keep diameter lines clear of slot witnesses and cutting planes.
from breakout import circles, choose
zones=circles(part, segments[-1][1])
for segment in segments:
    lo, hi, _ = segment
    obstacles = [lo, hi]
    for s in slots:
        obstacles.extend(x for x in (s["left"],s["right"],s["station"]) if lo<x<hi)
    mid = (lo+hi)/2
    best = max((lo+(hi-lo)*j/20 for j in range(3,18)),
               key=lambda pos: min(abs(pos-x) for x in obstacles) - .1*abs(pos-mid))
    segment.append(choose(best,lo,hi,obstacles,zones)-mid)
cuts = [next(s for s in slots if s["id"]==r["slot"]) for r in views["sections"]]
out=run/"views"
out.mkdir()
(out/"plan.json").write_text(json.dumps(dict(endSide=views["end"],segments=segments,chain=chain,slots=slots,cuts=cuts,
    expected=expected,title=part["title"],id=part["id"],material=part["material"],dpi=sheet["dpi"]),indent=2),"utf8")
