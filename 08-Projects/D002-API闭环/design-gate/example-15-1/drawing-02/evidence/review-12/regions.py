"""Render evidence only. Use measured view boxes from each drawing's own reopen log."""
from pathlib import Path
import re
import subprocess
import json
import sys

here = Path(__file__).resolve().parent
drawing = here.parents[1]


def render(folder, target):
    log = (folder / "run.log").read_text(encoding="utf-8-sig")
    boxes = re.findall(r"^VIEW BEFORE .+? xy_mm=([-\d.,]+) outline_mm=([-\d.,]+)", log, re.M)
    if len(boxes) != 5:
        raise ValueError("Require the five verified views")
    (x, y), (l, b, r, t) = [[float(k) for k in z.split(",")] for z in boxes[0]]
    shaft = json.loads((drawing.parent / "shaft.json").read_text(encoding="utf-8-sig"))
    start = x - shaft["total_length_mm"]/2
    notes = re.search(r"GEOMETRY BODY .+? 技术要求 .*? box_mm=([\d.,]+)", log)
    nx, ny, nu, nv = map(float, notes.group(1).split(","))
    specs = {"break": (l, y-21, start+39, y+21),
             "roughness": (l, t-14, r, t+20),
             "fits": (l, b-22, r, t+22),
             "technical": (nx-5, ny-6, nu+45, nv+7)}
    for i, key in ((1,"end"), (2,"section-left"), (3,"section-right"), (4,"detail")):
        left, lower, right, upper = map(float, boxes[i][1].split(","))
        specs[key] = (left-3, lower-11, right+8, upper+14)
    for keyway in json.loads((drawing.parent / "model-02-input.json").read_text(encoding="utf-8-sig"))["keyways"]:
        station = shaft["segments"][keyway["segment"]-1]["end_x_mm"]
        sx = start+station
        specs["shoulder-"+str(int(station))] = (sx-18, b-8, sx+18, t+20)
    target.mkdir(parents=True, exist_ok=False)
    for name, (left, bottom, right, top) in specs.items():
        rect = [left, 420-top, right-left, top-bottom]
        args = ["pdftoppm","-png","-singlefile","-r","203.2"]
        for flag, mm in zip(("-x","-y","-W","-H"),rect):
            args.extend([flag,str(round(mm*8))])
        subprocess.run(args+[str(folder/"D002-15-1.pdf"),str(target/name)],check=True)


if __name__ == "__main__":
    render(drawing/sys.argv[1],here/sys.argv[2])
