"""Replay actual B3a measurements; no SolidWorks process or output is needed."""
from pathlib import Path
import json
import sys
import subprocess
import tempfile
from copy import deepcopy

here=Path(__file__).resolve().parent
tools=Path("01-SolidWorks/shaft-views")
sys.path.insert(0,str(tools))
from completion import prepare
from check_annotations import parallel_gaps


def read(path):
    return json.loads(path.read_text("utf-8-sig"))


def reject(folder, reason, mutate):
    with tempfile.TemporaryDirectory() as name:
        target=Path(name)
        for key in ("plan","saved","reopened"):
            data=read(folder/(key+".json"))
            mutate(key,data)
            (target/(key+".json")).write_text(json.dumps(data),"utf8")
        proc=subprocess.run([sys.executable,"-B","-X","utf8",tools/"check_annotations.py",target],capture_output=True)
        errors=read(target/"gate.json")["errors"]
        assert proc.returncode==1 and any(error.startswith(reason) for error in errors),(errors,proc.stderr)
        assert not any(p.suffix.lower() in {".sldprt",".slddrw",".dwg",".pdf",".png"} for p in target.iterdir())
        print(folder, reason, errors, "exports=0")


def old(key,data):
    if key=="plan":
        data.update(complete=True,bores=[],details=[])
    else:
        data.update(mouths={},enlarged=[])


parts=[Path("08-Projects/D002-API闭环/design-gate/example-15-1"),Path("08-Projects/T002-shaft-beta")]
for part in parts:
    reject(part/"runs/b2r-b/annotations","gap ",old)
for distance,fail in ((.00065,True),(.0007,False),(.0009,False)):
    scene={"rows":[dict(name=str(y),lines=[[0,y,.01,y]],leader=None) for y in (0,distance)]}
    assert bool(list(parallel_gaps(scene)))==fail
for case in ("depth","reference","detail"):
    p=read(parts[0]/"part.json")
    data=read(parts[0]/"runs/probe01/native/readback.json")
    if case=="depth":
        data["holes"][0]["cylinder_depth_mm"]-=1
    if case=="reference":
        p["hole_notes"][1]["offset_from"]="missing"
    if case=="detail":
        p["detail_specs"]=[]
    try:
        prepare(p,{},data)
    except ValueError as exc:
        print(case,exc,"exports=0")
    else:
        raise AssertionError(case)


def spoil(key,data):
    if key!="reopened":
        return
    note=next(r for r in data["rows"] if r["kind"]=="note" and r["leader"] and r["value"].startswith("M"))
    if case=="radius":
        data["rows"]=[r for r in data["rows"] if not (r["kind"]=="note" and r["value"].startswith("R"))]
    if case=="reference":
        note["value"]+="?"
    elif case=="approach":
        note["leader"][:2]=data["mouths"]["H1"][:2]
    elif case=="clearance":
        x,y=note["text"][0][:2]
        data["enlarged"][0][:2]=[x,y]
    elif case=="scale":
        data["enlarged"][0][2]*=0.5


for case,reason in [("radius","missing radius:"),("reference","hole reference"),("approach","outside hole:"),
                    ("clearance","obstacle hole:"),("scale","changed enlarged")]:
    reject(parts[0]/"runs/probe01/final",reason,spoil)
