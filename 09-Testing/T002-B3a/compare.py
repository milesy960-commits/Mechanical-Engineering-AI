"""Cross-check the native gate report with B2 and the independent review-14 log."""
import json
import re
import sys
from pathlib import Path

a = Path("08-Projects/D002-API闭环/design-gate/example-15-1")
b = Path("08-Projects/T002-shaft-beta")
legacy = (a/"drawing-02/review-14/final-B/run.log").read_text("utf-8-sig")
mapped = dict(zip("shaft_segment_1_axis bearing_seat_left_axis shaft_segment_4_axis bearing_seat_right_axis shoulder_x366 keyway_1 keyway_4".split(),
                  "D1.cylinder D3.cylinder D4.cylinder D7.cylinder D6.end K1 K4".split()))
surfaces = dict(zip("Ra-D1 Ra-D2 Ra-D3 Ra-D4 Ra-D7 Ra-shoulder-left Ra-shoulder-right Ra-face A-A-side A-A-floor B-B-side B-B-floor".split(),
                    "D1.cylinder D2.cylinder D3.cylinder D4.cylinder D7.cylinder D1.end D4.end D6.end K1.sides K1.floor K4.sides K4.floor".split()))


def read(path):
    return json.loads(path.read_text("utf-8-sig"))


for root in (a,b):
    previous=None
    for run in sys.argv[1:]:
        out=root/"runs"/run/"annotations"
        gate=read(out/"gate.json")
        assert not gate["errors"] and gate["dimensions"]==read(out.parent/"views/readback.json")
        if previous:
            assert gate==previous
        previous=gate
        plan=read(out/"plan.json")
        assert all((out/("annotations."+ext)).stat().st_size for ext in ("SLDDRW","pdf","png"))
        rows=gate["readback"]
        print(run,root.name,len(gate["dimensions"]),"dimensions unchanged")
        if root==b:
            assert not plan["limits"] and plan["datums"]=={"A":"D3.axis"}
            assert plan["gtol"]==[dict(target="D4.cylinder",kind="circular_runout",datum="A",mm=.03)]
            assert len(plan["technical"])==2
            assert "D002" not in (out/"reopened.json").read_text("utf8")
            print("beta",sorted(rows))
            continue
        for label,target in plan["datums"].items():
            assert "GEOMETRY PASS DATUM "+label+" "+target.split(".")[0]+" " in legacy
            print(label,target,"OK")
        for ref,target in surfaces.items():
            val=rows["ra:"+target][2].replace(" ","")
            assert re.search(r"GB_RA "+ref+r" .*expected="+val+r"\s",legacy)
            print(target,val,"OK")
        assert "GENERAL_FINISH "+rows["ra:remaining"][2].replace(" ","") in legacy
        assert "".join(rows["technical"][2].split()) in legacy
        for ref,target in mapped.items():
            f=next(x for x in plan["gtol"] if x["target"]==target)
            assert f"FRAME_VALUE {ref} {f['kind']} {f['mm']:.3f}" in legacy
            print(ref,f,"OK")
        for item in plan["limits"]:
            name=item["dimension"]
            if "." in name:
                name=("KeyWidth" if name.endswith(".width") else "KeyDepth")+("A" if name.startswith("K1.") else "B")
            if "fit" in item:
                line=next(l for l in legacy.splitlines() if "GB_FIT "+name+" " in l)
                assert item["fit"] in line and all(f"{abs(item[k]):.3f}" in line for k in ("lower","upper") if item[k])
            else:
                assert f"TEXT DIM {name} 0.2 " in legacy and item["lower"]==-.2 and item["upper"]==0
            print(item,"OK")
