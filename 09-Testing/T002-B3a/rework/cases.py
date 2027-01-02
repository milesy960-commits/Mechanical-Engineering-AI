"""Real 2023 SP5 readings from afd9442. Run the production gate without CAD."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
checker = Path("01-SolidWorks/shaft-views/check_annotations.py")


def read(file):
    return json.loads(file.read_text("utf-8-sig"))


def reject(folder, expected):
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for file in ("plan.json", "saved.json", "reopened.json"):
            shutil.copyfile(folder/file, work/file)
        proc = subprocess.run([sys.executable, "-B", "-X", "utf8", checker, work],
                              capture_output=True, encoding="utf8")
        errors = read(work/"gate.json")["errors"]
        assert proc.returncode == 1 and expected in errors, (proc, errors)
        assert not any(f.suffix.lower() in {".slddrw", ".pdf", ".png"} for f in work.iterdir())
        print(folder.name, expected, "exit=1 exports=0")


def unchanged(old, current):
    before, after = read(old/"gate.json"), read(current/"gate.json")
    assert before["dimensions"] == after["dimensions"] and not after["errors"]
    assert before["readback"].keys() == after["readback"].keys()
    for key, v in before["readback"].items():
        w = after["readback"][key]
        if key.endswith(".sides"):
            assert v[:3] == w[:3] and v[3][0] == w[3][0]
        elif key.endswith(".floor"):
            assert v[:3] == w[:3] and v[3][0] == w[3][0]
        else:
            assert v == w, (key, v, w)
    for file in ("saved.json","reopened.json"):
        base, new = read(old/file), read(current/file)
        assert base["views"] == new["views"]
        assert len(base["rows"]) == len(new["rows"])
        for row, updated in zip(base["rows"], new["rows"]):
            if row["kind"]=="ra" and row["view"]>=3:
                s = read(current/"plan.json")["cuts"][row["view"]-3]
                x,y = new["views"][row["view"]-1]
                pts=updated["leader"]
                assert len(pts)==9 and abs(pts[1]-pts[4])<1e-7 and abs(pts[0]-pts[3])>.001
                if abs(row["tip"][0]-x-s["diameter"]/2+s["depth"])<1e-7:
                    assert abs((updated["tip"][1]-y)/s["width"]-.20)<1e-6
                    assert updated["leader"][-5]<y
                    assert row["tip"][:2]==updated["tip"][:2]
                else:
                    assert abs(updated["tip"][1]-y-s["width"]/2)<1e-7
                    assert updated["leader"][4]<updated["tip"][1]
                    assert max(max(t[1],t[3]) for t in updated["text"])>y
                continue
            assert row == updated, (row["name"], updated["name"])
    print(current, "unchanged other annotations, floor tips, attachments and values")


arrow = here/"arrow"
reject(arrow, next(x for x in read(arrow/"gate.json")["errors"] if x.startswith("arrow clearance ")))
for case, part in (("primary","D002-API闭环/design-gate/example-15-1"),
                   ("beta","T002-shaft-beta")):
    old = here/"afd9442"/case
    for slot in read(old/"plan.json")["cuts"]:
        key = slot["id"]
        for problem in [f"endpoint {key}.floor",f"cross ra:{key}.floor / {key}.width",
                        f"parallel ra:{key}.floor / {key}.width"]:
            reject(old, problem)
    old = here.parent/"rework2/c266756"/case
    for slot in read(old/"plan.json")["cuts"]:
        key=slot["id"]
        reject(old,f"leader intersection ra:{key}.floor / ra:{key}.sides")
        reject(old,f"missing shelf ra:{key}.floor")
    if "--negative-only" not in sys.argv:
        for run in ("b2r-a","b2r-b"):
            unchanged(old, Path("08-Projects")/part/"runs"/run/"annotations")
