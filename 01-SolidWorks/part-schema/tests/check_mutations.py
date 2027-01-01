"""Run from repository root. Mutations only affect a disposable test tree."""
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

CASES = {
    "unsupported_holes": 'not holes or (sorted(h["kind"] for h in holes) == ["pin", "threaded"]\n            and all(h["end"] == "left" for h in holes))',
    "coincident": 'side != other["end"] or center != other["location_yz_mm"]',
    "duplicate_chain": "a != b, f\"/axial_chain",
    "closed_chain": "a != b, f\"/axial_chain",
    "target": 'row["target"] in targets[row["kind"]]',
    "chain": 'row[key] in stations',
    "slot_dimension": 'key in slots and kind in options',
    "section": 'key in slots, f"/views/sections',
    "detail": 'ref in shoulders',
    "breakout": 'ref in holes',
    "mouth": 'mouth <= edge[2]-trim',
    "depth": '0 < hole[depth] <= available',
    "overlap": 'min(b,right) <= max(a,left)',
    "repeat": '(a,b) != (left,right), path+"start_x_mm"',
    "projection": 'views["main"] == "front"',
}


def main():
    package = Path("01-SolidWorks/part-schema")
    beta = Path("08-Projects/T002-shaft-beta")
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        shutil.copytree(package, root/package)
        shutil.copytree(beta, root/beta, ignore=shutil.ignore_patterns("runs"))
        original = (package/"validate_part.py").read_text(encoding="utf8")
        for name, token in CASES.items():
            if original.count(token) != 1:
                raise RuntimeError("Review mutation selector " + name)
            # Replace only the predicate, keeping the diagnostic arguments.
            predicate = token.split(', f"/axial_chain')[0].split(", f\"/views")[0].split(', path+')[0]
            mutant = original.replace(token, "True" + token[len(predicate):])
            (root/package/"validate_part.py").write_text(mutant, encoding="utf8")
            proc = subprocess.run([sys.executable, "-B", "-m", "unittest",
                                   "test_contract.Contract.test_"+name],
                                  cwd=root/package/"tests", text=True, capture_output=True, timeout=60)
            if proc.returncode != 1 or "FAILED (failures=1)" not in proc.stderr:
                raise RuntimeError(name + " survived or crashed: " + proc.stderr)
            print(name, "detected")


if __name__ == "__main__":
    main()
