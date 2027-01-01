"""Exercise the real entry point before the COM boundary, in disposable packages."""
import json
import subprocess
import tempfile
from pathlib import Path

entry = Path("01-SolidWorks/run-shaft.ps1").resolve()
seed = Path("08-Projects/T002-shaft-beta/part.json")
for case, expected in [("hole", "coincident holes"), ("duplicate", "duplicate or closed"),
                       ("cycle", "duplicate or closed"), ("occupied", "FileExistsError")]:
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        part = json.loads(seed.read_text("utf-8-sig"))
        if case == "hole":
            for i in range(2):
                part["holes"].append(dict(id="hole"+str(i), kind="pin", end="left",
                                          location_yz_mm=[0,0], diameter_mm=4, depth_mm=10))
                for name in ("location_yz_mm/0","location_yz_mm/1","diameter_mm","depth_mm"):
                    part["sources"][f"/holes/{i}/{name}"] = "test"
        elif case == "duplicate":
            part["axial_chain"].append(dict(part["axial_chain"][0]))
        elif case == "cycle":
            part["axial_chain"].append(dict(start="D4.start", end="D4.end"))
        else:
            (folder/"runs/locked").mkdir(parents=True)
            (folder/"runs/locked/marker").write_text("untouched")
        (folder/"part.json").write_text(json.dumps(part), "utf8")
        def snapshot():
            return {p:p.read_bytes() if p.is_file() else None for p in folder.rglob("*")}
        before = snapshot()
        proc = subprocess.run(["powershell", "-NoProfile", "-STA", "-ExecutionPolicy", "Bypass",
              "-File", str(entry), "-ModelOnly", "-PartDirectory", tmp, "-RunId", "locked"],
              capture_output=True, timeout=45)
        if not proc.returncode or expected.encode() not in proc.stderr or before != snapshot():
            raise RuntimeError((case, proc.returncode, proc.stderr))
        print(case, expected, "exit", proc.returncode, "unchanged, no process log or CAD")
