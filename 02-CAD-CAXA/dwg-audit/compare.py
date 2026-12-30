"""Compare drawing-stage run.log against the two independent diagnostic DXFs."""
from collections import Counter, defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import sys

import ezdxf

SOURCES = {"AutoCAD": "autocad/model.dxf", "CAXA": "caxa/input.dxf"}


def unique(items, name):
    if len(items) != 1:
        raise ValueError(f"{name}: expected exactly one match, got {len(items)}")
    return next(iter(items))


def text_of(block):
    return [a.plain_text().strip() for a in block if a.dxftype() in ("TEXT", "MTEXT")]


def sw_dimensions(log):
    parts, anchors = defaultdict(list), defaultdict(set)
    for key, part, x, y in re.findall(
            r"^TEXT DIM (\S+) (.*?) [-.,\d]+ pos=([-\d.]+),([-\d.]+)", log, re.M):
        parts[key].append(part.strip().replace("<MOD-DIAM>", "Ø"))
        anchors[key].add((float(x), float(y)))
    entries = {}
    for key, nominal in re.findall(r"^Dimension (\S+)=([\d.]+) mm", log, re.M):
        if key in entries:
            raise ValueError(f"Duplicate measurement {key}")
        tokens = parts[key]
        display = "".join(tokens)
        fields = [s for s in tokens if s != "Ø"]
        fit = fields.pop() if re.fullmatch(r"[A-Za-z]+\d+", fields[-1]) else ""
        base, *dev = fields
        if float(base.strip("()")) != float(nominal):
            raise ValueError(f"{key}: displayed nominal differs from SW measurement")
        if not dev:
            tol = None
        elif len(dev) == 4 and dev[:2] == ["+", "+"]:
            tol = (float(dev[2]), float(dev[3]))
        elif len(dev) == 3 and dev[:2] == ["-", "0"]:
            tol = (0.0, -float(dev[2]))
        else:
            raise ValueError(f"Unsupported SW deviation format: {key} {dev}")
        template = ("Ø" if "Ø" in tokens else "") + base.replace(nominal, "<>") + fit
        entries[key] = (unique(anchors[key], key), float(nominal), display, tol, template)
    if not entries or set(parts) != set(entries):
        raise ValueError("Incomplete dimensions in SW log")
    return entries


def deviations(tol):
    if tol is None:
        return "—"
    return "/".join(f"{v:+g}" if v else "0" for v in tol)


def dim_rows(log, docs):
    expected = sw_dimensions(log)
    unused = {k: list(doc.modelspace().query("DIMENSION")) for k, doc in docs.items()}
    for key, (xy, nominal, display, tol, template) in expected.items():
        row = dict(id=key, sw_xy_mm=",".join(map(str, xy)), sw_mm=nominal,
                   sw_upper_lower_mm=deviations(tol), sw_format=template)
        good = True
        for app, doc in docs.items():
            pool = unused[app]
            a = unique([e for e in pool if math.dist(xy, tuple(e.dxf.text_midpoint)[:2]) <= 0.01], key)
            pool.remove(a)
            v = a.override()
            cad_tol = (v.get("dimtp") or 0, -(v.get("dimtm") or 0)) if v.get("dimtol") else None
            value = a.get_measurement()
            fmt = re.sub("%%c", "Ø", a.dxf.text, flags=re.I).replace(" ", "")
            rendered = "".join(text_of(doc.blocks[a.dxf.geometry]))
            ok = (a.dxf.dimtype & 15 == 0 and abs(value - nominal) <= 1e-6
                  and fmt == template and rendered == display and cad_tol == tol)
            good &= ok
            row.update({app + "_handle": a.dxf.handle, app + "_mm": round(value, 8),
                        app + "_upper_lower_mm": deviations(cad_tol), app + "_format": fmt,
                        app + "_text_match": rendered == display})
        yield {**row, "match": good}
    if any(unused.values()):
        raise ValueError("Unexpected additional dimensions")


def frame_data(doc):
    for a in doc.modelspace().query("TOLERANCE INSERT"):
        if a.dxftype() == "TOLERANCE":
            raw = a.dxf.content.replace("^J", "")
            tokens = [s for s in re.sub(r"\{\\Fgdt;(.)\}", r"\1", raw).split("%%v") if s]
            kind = a.dxftype()
        else:
            name = a.dxf.name
            tokens = text_of(doc.blocks[name])
            if name.startswith("SW_GTOL_"):
                tokens.insert(0, "runout-block")
            elif not name.startswith("*X") or not tokens or tokens[0] not in ("g", "i"):
                continue
            kind = "INSERT " + name
        yield (a, kind, " ".join(tokens))


def frame_rows(log, docs):
    pending = None
    pools = {k: list(frame_data(doc)) for k, doc in docs.items()}
    for line in log.splitlines():
        if line.startswith("GEOMETRY PASS FRAME_VALUE "):
            if pending:
                raise ValueError("Unpaired frame name")
            pending = line.split()[3:]
        m = re.match(r"GEOMETRY BODY .*? <IGTOL-(\w+)> (.*?) box_mm=([-.,\d]+)", line)
        if not m:
            continue
        feature, category, expected = pending
        pending = None
        symbol, text, box = m.groups()
        x1, y1, x2, y2 = map(float, box.split(","))
        expected_code = {"CYL": "g", "SYMMETRY": "i", "SRUN": "runout-block"}[symbol]
        row = dict(feature=feature, type=category, sw_value_datum=text, sw_box_mm=box)
        good = expected == text.split()[0]
        for app, pool in pools.items():
            hits = [item for item in pool if min(math.dist(tuple(item[0].dxf.insert)[:2], (x, (y1+y2)/2))
                                                 for x in (x1, x2)) <= 0.01]
            a, kind, actual = match = unique(hits, feature)
            pool.remove(match)
            row.update({app + "_handle": a.dxf.handle, app + "_object": kind,
                        app + "_content": actual})
            good &= actual == expected_code + " " + text
        yield {**row, "match": good}
    if pending or any(pools.values()):
        raise ValueError("Unpaired frames")


def annotation_rows(log, docs):
    """Find SW finish, note and datum blocks by position, then compare their text."""
    pools = {k: [e for e in x.modelspace().query("INSERT")
                 if e.dxf.name.startswith(("SW_NOTE_", "SW_DATUMTAG_", "SW_SFSYMBOL_"))]
             for k, x in docs.items()}
    for target, text, box in re.findall(r"^GEOMETRY BODY (.*?/细节项目\d+) (.+?) box_mm=([-.,\d]+)", log, re.M):
        if target.startswith("图纸") or text.startswith("<") or re.fullmatch(r"\w-\w", text):
            continue
        x, y, u, v = map(float, box.split(","))
        row = dict(sw_id=target, sw_text=text, sw_box_mm=box)
        good = True
        for app, pool in pools.items():
            hits = [e for e in pool if x-1 <= e.dxf.insert.x <= u+1 and y-1 <= e.dxf.insert.y <= v+1]
            a = unique(hits, target)
            pool.remove(a)
            actual = " ".join(text_of(docs[app].blocks[a.dxf.name]))
            row.update({app + "_handle": a.dxf.handle, app + "_name": a.dxf.name, app + "_text": actual})
            good &= text.split() == actual.split()
        yield {**row, "match": good}
    if any(pools.values()):
        raise ValueError("Unpaired annotations")


def inventory(doc):
    entities = doc.modelspace()
    layers = Counter(a.dxf.layer for a in entities)
    lines = Counter((a.dxf.layer, a.dxf.linetype, a.dxf.lineweight) for a in entities.query("LINE"))
    return dict(version=doc.dxfversion, total=len(entities), types=Counter(a.dxftype() for a in entities),
                global_linetype_scale=doc.header.get("$LTSCALE"),
                line_patterns_mm={a.dxf.name: [round(n, 6) for n in a.simplified_line_pattern()]
                                  for a in doc.linetypes if a.dxf.name in {k[1] for k in lines}},
                linear_dim_styles=Counter(a.dxf.dimstyle for a in entities.query("DIMENSION")),
                dim_text_styles=Counter(t.dxf.style for a in entities.query("DIMENSION")
                                        for t in doc.blocks[a.dxf.geometry] if t.dxftype() == "MTEXT"),
                layers={a.dxf.name: [layers[a.dxf.name], a.dxf.linetype, a.dxf.lineweight] for a in doc.layers},
                lines=[[*info, n] for info, n in sorted(lines.items())],
                styles={a.dxf.name: [a.dxf.font, a.dxf.bigfont, a.get_extended_font_data()[0]]
                        for a in doc.styles if a.dxf.name.startswith("SLD")})


def main(sw, evidence, out):
    log = sw.read_text(encoding="utf-8-sig")
    if "GEOMETRY BEGIN REOPEN" not in log or "GEOMETRY END REOPEN failures=0" not in log:
        raise ValueError("Expected a passing SolidWorks reopen record")
    docs = {k: ezdxf.readfile(evidence / path) for k, path in SOURCES.items()}
    results = {k: inventory(doc) for k, doc in docs.items()}
    native = (evidence/"autocad/console.log").read_text(encoding="utf-8-sig")
    tokens = re.findall(r'^\("ENTITY" "(\w+)" "(\w+)" "([^"]+)"\)', native, re.M)
    decoded = [(a.dxf.handle, a.dxftype(), a.dxf.layer) for a in docs["AutoCAD"].modelspace()]
    if not tokens or sorted(tokens) != sorted(decoded):
        raise ValueError("AutoCAD console and DXF disagree on entity handles, layers or types")
    ui = json.loads((evidence/"caxa/native.json").read_text(encoding="utf-8"))
    if sum(ui["types"].values()) != ui["total"]:
        raise ValueError("Inconsistent CAXA transcript")
    results["AutoCAD"]["console_verified_handles"] = len(tokens)
    results["CAXA"]["UI_linear_count_matches_dxf"] = ui["types"]["线性尺寸"] == results["CAXA"]["types"]["DIMENSION"]
    results["SW_run_log_sha256"] = hashlib.sha256(sw.read_bytes()).hexdigest()
    out.mkdir(exist_ok=True, parents=True)
    for name, reader in (("dimensions", dim_rows), ("frames", frame_rows), ("annotations", annotation_rows)):
        rows = list(reader(log, docs))
        if not rows:
            raise ValueError("Empty table " + name)
        with (out/(name+".tsv")).open("w", encoding="utf-8", newline="") as stream:
            table = csv.DictWriter(stream, fieldnames=list(rows[0]), delimiter="\t", lineterminator="\n")
            table.writeheader()
            table.writerows(rows)
        results[name] = dict(matched=sum(r["match"] for r in rows), total=len(rows))
        print(name, results[name])
    (out/"inventory.json").write_text(json.dumps(results, ensure_ascii=False, indent=2)+"\n", encoding="utf-8", newline="\n")
    if (not results["CAXA"]["UI_linear_count_matches_dxf"]
            or any(results[n]["matched"] != results[n]["total"] for n in ("dimensions", "frames", "annotations"))):
        raise SystemExit("Discrepancy detected, see tables")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
