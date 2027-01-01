"""Fixture mappings only. Run at repo root with one or more fresh run IDs."""
from pathlib import Path
import json
import re
import sys

a = Path("08-Projects/D002-API闭环/design-gate/example-15-1")
b = Path("08-Projects/T002-shaft-beta")
baseline = (a/"drawing-02/review-14/final-B/run.log").read_text("utf-8-sig")
old = {k:float(v) for k,v in re.findall(r"^Dimension (\S+)=([\d.]+) mm",baseline,re.M)}
aliases = {"K1":"K1.length","K2":"K4.length","K3":"K4.gap_to_end",
           "KeyWidthA":"K1.width","KeyDepthA":"K1.diameter_minus_depth",
           "KeyWidthB":"K4.width","KeyDepthB":"K4.diameter_minus_depth"}
print("Outside axial/slot dimension list: PinOffset",old.pop("PinOffset"))
expected = json.loads((b/"expected.json").read_text("utf-8-sig"))
beta = dict(zip("left.diameter hub.diameter seat.diameter tail.diameter left.length hub.length seat.length overall drive.length drive.start_from_segment drive.width drive.diameter_minus_depth".split(),
                "D1 D2 D3 D4 A1 A2 A3 A4 K1.length K1.start_from_segment K1.width K1.diameter_minus_depth".split()))
for name in sys.argv[1:]:
    for root,source,mapping,count in [(a,old,aliases,22),(b,expected["dimensions_mm"],beta,12)]:
        path = root/"runs"/name/"views"
        data = json.loads((path/"readback.json").read_text("utf-8-sig"))
        log = (path/"run.log").read_text("utf-8-sig")
        if len(data)!=count or len(source)!=count or log.count("contacts=0")!=2:
            raise ValueError(path)
        for key,value in source.items():
            target = mapping.get(key,key)
            if data[target]!=value:
                raise ValueError((name,key,data[target],value))
            print(name,root.name,key,target,value,"delta=0")
        if root==b and ("D002" in log or "D002" in (path/"plan.json").read_text("utf8")):
            raise ValueError("Cross-part label")
        for ext in ("SLDDRW","pdf","png"):
            if not (path/("views."+ext)).stat().st_size:
                raise ValueError(ext)
