"""Run at repository root. Keep the old PDFs and native scenes untouched."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from shutil import copyfile

q=Path("01-SolidWorks/shaft-views")
sys.path.insert(0,str(q))
from breakout import choose

base=Path(__file__).resolve().parents[1]
parts=[next(Path("08-Projects").glob("D002-*/design-gate/example-15-1")),
       Path("08-Projects/T002-shaft-beta"),base/"left",base/"right"]


def reject(root,kind):
    f=root/"runs/probe01/final"
    with TemporaryDirectory() as tmp:
        d=Path(tmp)
        for name in ("plan.json","saved.json","reopened.json"):
            copyfile(f/name,d/name)
        if kind=="width":
            args=[q/"pdf_weights.py",d,f/"annotations.pdf"]
            report="weights.json"
        else:
            args=[q/"check_annotations.py",d]
            report="gate.json"
        proc=subprocess.run([sys.executable,"-B",*args],capture_output=True)
        data=json.loads((d/report).read_text())
        errors=data["errors"]
        assert proc.returncode==1 and errors,(root,errors)
        if kind=="width":
            assert set(errors)>={"dimension","outline"}
        else:
            assert any(s.startswith("breakout ") for s in errors)
        assert not any(p.suffix!=".json" for p in d.iterdir())
        print(root.name,kind,errors,data.get("measured_mm",""),"exports=0")


if __name__=="__main__":
    for part in parts:
        reject(part,"width")
    for part in parts[2:]:
        reject(part,"breakout")
    try:
        choose(.005,0,.01,[0,.01],[(.005,.012)])
    except ValueError as exc:
        print("no room",exc,"exports=0")
    else:
        raise AssertionError("unplaceable diameter accepted")
