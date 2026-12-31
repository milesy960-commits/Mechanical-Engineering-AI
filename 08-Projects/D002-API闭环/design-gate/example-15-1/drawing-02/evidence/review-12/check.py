"""Compare native reopen records, keeping both repeated diameters and repeated GTOL values."""
from pathlib import Path
import re
import sys
import json

here = Path(__file__).resolve().parent
drawing = here.parents[1]


def inspect(folder):
    log = (folder/"run.log").read_text(encoding="utf-8-sig")
    if "GEOMETRY END REOPEN failures=0" not in log:
        raise ValueError("No verified reopen")
    result = {}
    for label, pattern in (
        ("dimensions", r"^Dimension (\S+)=([\d.]+) mm"),
        ("frames", r"^GEOMETRY PASS FRAME_VALUE (\S+) (\S+ [\d.]+)"),
        ("datums", r"^GEOMETRY PASS DATUM (\S+) (\S+) ")):
        rows = re.findall(pattern, log, re.M)
        if not rows or len(dict(rows)) != len(rows):
            raise ValueError("Missing or duplicate " + label)
        result[label] = dict(rows)
    for ext, header in (("dwg", b"AC10"), ("pdf", b"%PDF-"), ("png", b"\x89PNG")):
        with (folder/("D002-15-1."+ext)).open("rb") as stream:
            if not stream.read(len(header)) == header:
                raise ValueError(ext)
    if (folder/"D002-15-1.SLDDRW").stat().st_size==0:
        raise ValueError("Empty native drawing")
    return result


baseline = inspect(drawing/"review-11/run-B")
for arg in sys.argv[1:]:
    run = drawing/arg
    actual = inspect(run)
    if actual != baseline:
        raise ValueError(f"{arg} differs from baseline: {actual}")
    print(arg, "matches baseline", {k: len(v) for k, v in actual.items()})
print(json.dumps(baseline, indent=2))
