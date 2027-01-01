"""Exercise the same pre-export process against corrupted copies of native readings."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

gate = Path(__file__).with_name("check_annotations.py")
root = Path(sys.argv[1])


def read(name):
    return json.loads((root/name).read_text("utf-8-sig"))


def run(test):
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        for file in ("plan.json","saved.json","reopened.json"):
            data = read(file)
            if file=="reopened.json" and test:
                rows = data["rows"]
                body = next(r for r in rows if r["kind"]=="note" and r["value"].startswith("技术要求"))
                ra = next(r for r in rows if r["kind"]=="ra" and r["view"]>=3 and r["tip"][1]>data["views"][r["view"]-1][1])
                if test=="contact":
                    body["text"]=next(r for r in rows if r["value"]=="(")["text"]
                if test=="obstacle contour":
                    x,y=data["views"][1]
                    body["text"]=[[x,y,x+.003,y+.003]]
                if test=="obstacle dimension":
                    line=next(r for r in rows if r["kind"]=="dim" and r["name"].startswith("A"))["lines"][-1]
                    x,y=line[:2]
                    body["text"]=[[x,y,x+.003,y+.003]]
                if test=="outside":
                    x,y=ra["tip"][:2]
                    ra["leader"][-6:-4]=[2*x-ra["leader"][-6],2*y-ra["leader"][-5]]
                if test=="center":
                    slot=data["views"][ra["view"]-1]
                    ra["tip"][1]=ra["leader"][-2]=slot[1]
                if test=="attachment":
                    ra["refs"]=0
            (d/file).write_text(json.dumps(data),"utf8")
        result=subprocess.run([sys.executable,"-B","-X","utf8",str(gate),tmp],capture_output=True)
        errors=json.loads((d/"gate.json").read_text("utf8"))["errors"]
        if test:
            fragment={"obstacle contour":"obstacle technical / contour",
                      "obstacle dimension":"obstacle technical / A"}.get(test,test+" ")
            assert result.returncode and any(s.startswith(fragment) for s in errors), (test,errors)
        else:
            assert not result.returncode and not errors, errors
        assert not any(p.suffix.lower() in (".slddrw",".pdf",".png") for p in d.iterdir())
        print(test or "control",errors,"exports=0")


for scenario in ("","contact","obstacle contour","obstacle dimension","outside","center","attachment"):
    run(scenario)
