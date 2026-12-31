"""Read actual PDF paths in paper mm, and render unmodified printer output using Poppler."""
import json
import math
from pathlib import Path
import subprocess
import sys

import pymupdf as pdf

MM = 25.4 / 72


def line_sample(lines, segment):
    """Choose the closest complete stroke in either direction, independently of width."""
    a, b = segment[:2], segment[2:]

    def error(line):
        p, q, width = line
        return min(max(math.dist(a, p), math.dist(b, q)),
                   max(math.dist(a, q), math.dist(b, p)))

    p, q, width = match = min(lines, key=error)
    if error(match) > 0.4:
        raise ValueError(f"No PDF segment within 0.4 mm of {segment}")
    nominal = math.dist(a, b)
    measured = math.dist(p, q)
    return dict(target=segment, start_mm=p, end_mm=q, max_endpoint_error_mm=round(error(match), 5),
                length_mm=round(measured, 5), width_mm=round(width, 5), scale=round(measured/nominal, 6))


def measure(source, output, spec):
    output.mkdir(parents=True, exist_ok=True)
    with pdf.open(source) as doc:
        if len(doc) != 1:
            raise ValueError("Expected one sheet")
        page = doc[0]
        size = [round(x * MM, 4) for x in (page.rect.width, page.rect.height)]
        lines = []
        for path in page.get_drawings():
            if path["type"] not in ("s", "fs"):
                continue
            for item in path["items"]:
                if item[0] == "l":
                    p, q = [(round(pt.x * MM, 5), round((page.rect.height-pt.y) * MM, 5))
                            for pt in item[1:3]]
                    lines.append((p, q, path["width"]*MM))
        result = dict(producer=doc.metadata["producer"], pages=len(doc), size_mm=size,
                      fonts=sorted({f[3] for f in page.get_fonts()}), raster_images=len(page.get_images()),
                      samples={k: line_sample(lines, v) for k, v in spec["lines"].items()})
        (output / "print.json").write_text(json.dumps(result, ensure_ascii=False, indent=2),
                                            encoding="utf-8", newline="\n")
        print(source, size, result["samples"])
        if max(abs(x-y) for x, y in zip(size, spec["sheet_mm"])) > 0.5:
            raise ValueError("Unexpected sheet")
        if any(abs(m["scale"]-1) > 0.002 for m in result["samples"].values()):
            raise ValueError("Unexpected scale")
    # Crop coordinates in paper mm, from top left. No editing or substitution of glyphs.
    for name, box in {"A2": None, **spec["details"]}.items():
        dpi = 254 if box else 203.2
        cmd = ["pdftoppm", "-singlefile", "-png", "-r", str(dpi)]
        if box:
            for arg, value in zip(("-x", "-y", "-W", "-H"), box):
                cmd += [arg, str(round(value * dpi/25.4))]
        subprocess.run(cmd + [str(source), str(output / name)], check=True)


if __name__ == "__main__":
    measure(Path(sys.argv[1]), Path(sys.argv[2]), json.loads(Path(sys.argv[3]).read_text(encoding="utf-8")))
