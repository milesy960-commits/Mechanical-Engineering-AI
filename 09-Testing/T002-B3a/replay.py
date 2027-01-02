"""Replay exported B3a measurements and two native rejection fixtures without CAD."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

here = Path(__file__).resolve().parent
tool = Path("01-SolidWorks/shaft-views")
runs = ["b2r-a", "b2r-b"]


def invoke(script, *args, reject=False):
    proc = subprocess.run([sys.executable,"-X","utf8","-B",str(script),*args])
    if proc.returncode != int(reject):
        raise RuntimeError((script,args,proc.returncode))


def replay(path, reject=False):
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        for name in ("plan.json","saved.json","reopened.json"):
            (work/name).write_bytes((path/name).read_bytes())
        invoke(tool/"check_annotations.py",work,reject=reject)
        actual = json.loads((work/"gate.json").read_text("utf8"))
        expected = json.loads((path/"gate.json").read_text("utf8"))
        if reject:
            # Earlier rejected scenes can trigger additional checks. Preserve every old failure.
            assert set(expected["errors"]).issubset(actual["errors"])
            assert any(x.startswith("leader ") for x in actual["errors"])
            expected["errors"] = actual["errors"]
        if actual != expected:
            raise ValueError(path)


invoke(here/"compare.py",*runs)
for part in ("D002-API闭环/design-gate/example-15-1","T002-shaft-beta"):
    for run in runs:
        path=Path("08-Projects")/part/"runs"/run/"annotations"
        replay(path)
        invoke(tool/"negative_annotations.py",path)
for fixture in ("rejected","rejected-native"):
    replay(here/fixture, reject=True)
invoke(here/"rework/cases.py")
invoke(here/"rework2/intersections.py")
