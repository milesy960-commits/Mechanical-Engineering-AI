"""Compare each checked native leader with its exported PDF stroke and arrow vertex.

Run with PyMuPDF installed. Inputs are complete drawing run directories.
Coordinates use the sheet's lower left corner, in mm.
"""
import argparse
import math
import re
from pathlib import Path

import pymupdf


def verify(folder, tolerance):
    log = (folder / "run.log").read_text(encoding="utf-8-sig")
    rebuilt = (folder / "stages/12-PrintLayoutFix/run.log").read_text(encoding="utf-8-sig")
    pattern = r"^GEOMETRY PASS LANDING (\S+) (.*?) tip_mm=([\d.,-]+)"
    checked = re.findall(pattern, log, re.M)
    if not checked or checked != re.findall(pattern, rebuilt, re.M):
        raise ValueError("Missing or inconsistent native tips")
    with pymupdf.open(next(folder.glob("*.pdf"))) as doc:
        if len(doc) != 1:
            raise ValueError("Expected one sheet")
        page = doc[0]
        scale = 25.4 / 72

        def xy(point):
            return point.x * scale, (page.rect.height - point.y) * scale

        vertices, strokes = [], []
        for path in page.get_drawings():
            for item in path["items"]:
                if item[0] != "l":
                    continue
                a, b = map(xy, item[1:])
                if "f" in path["type"]:
                    vertices.extend((a, b))
                if "s" in path["type"]:
                    strokes.extend(((a, b), (b, a)))
        failed = []
        for key, name, coords in checked:
            tip = tuple(map(float, coords.split(",")))
            lines = re.findall(r"^GEOMETRY LEADER " + re.escape(name) + r" segment_mm=([\d.,-]+)", log, re.M)
            edge = next(p for p in (list(map(float, row.split(","))) for row in lines)
                        if math.dist(p[2:], tip) < 0.001)
            near = min(vertices, key=lambda pt: math.dist(pt, tip))
            error = math.dist(near, tip)
            stroke = min(max(math.dist(a, edge[:2]), math.dist(b, tip)) for a, b in strokes)
            ok = max(error, stroke) <= tolerance
            print(f"{folder.name}\t{key}\t{coords}\t{near[0]:.4f},{near[1]:.4f}\t"
                  f"{error:.4f}\t{stroke:.4f}\t{'PASS' if ok else 'FAIL'}")
            if not ok:
                failed.append(key)
        if failed:
            raise ValueError(f"PDF leader mismatch {failed}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", nargs="+", type=Path)
    parser.add_argument("--tolerance-mm", type=float, default=0.10)
    args = parser.parse_args()
    print("run\ttarget\tnative_mm\tpdf_mm\ttip_error_mm\tstroke_error_mm\tresult")
    for folder in args.folders:
        verify(folder, args.tolerance_mm)
