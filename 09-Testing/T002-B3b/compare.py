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
aliases["PinOffset"]="H2.offset"
expected = json.loads((b/"expected.json").read_text("utf-8-sig"))
beta = dict(zip("left.diameter hub.diameter seat.diameter tail.diameter left.length hub.length seat.length overall drive.length drive.start_from_segment drive.width drive.diameter_minus_depth".split(),
                "D1 D2 D3 D4 A1 A2 A3 A4 K1.length K1.start_from_segment K1.width K1.diameter_minus_depth".split()))
for root,source,mapping in [(a,old,aliases),(b,expected["dimensions_mm"],beta)]:
    run=root/"runs/probe01"
    first=None
    for name in ("final-a","final"):
        folder=run/name
        gate=json.loads((folder/"gate.json").read_text("utf8"))
        assert not gate["errors"]
        data=gate["dimensions"]
        assert len(data)==len(source)
        for key,value in source.items():
            target=mapping.get(key,key)
            assert data[target]==value,(target,value,data[target])
            print(root.name,name,key,target,value,"delta=0")
        log=(folder/"run.log").read_text("utf-8-sig")
        assert log.count("BREAKOUT count="+str(int(root==a)))==2
        if root==a:
            for key in ("hole:H1","hole:H2","radius:D2.end"):
                note=gate["readback"][key][2]
                assert "".join(note.split()) in "".join(baseline.split()),note
                print(key,note)
            assert log.count("DETAIL Ⅰ 2")==2 and "Ⅰ2:1" in baseline
        else:
            assert "D002" not in log and not any(k.startswith("hole:") for k in gate["readback"])
        for suffix in ("pdf","SLDDRW","png","dwg"):
            assert (folder/("annotations."+suffix)).stat().st_size
        assert (folder/"annotations.dwg").read_bytes().startswith(b"AC10")
        if first is not None:
            assert gate==first
        first=gate
        print(root.name,name,"PASS")

for side in ("left","right"):
    folder=Path(__file__).resolve().parent/side/"runs/probe01/final"
    plan=json.loads((folder/"plan.json").read_text("utf8"))
    gate=json.loads((folder/"gate.json").read_text("utf8"))
    assert plan["endSide"]==side and [h["end"] for h in plan["bores"]]==[side]
    assert not gate["errors"] and len(gate["dimensions"])==12
    assert gate["readback"]["hole:H1"][1]>0
    assert (folder/"run.log").read_text("utf8").count("BREAKOUT count=1")==2
    assert (folder/"annotations.dwg").read_bytes().startswith(b"AC10")
    print(side,"PASS")
