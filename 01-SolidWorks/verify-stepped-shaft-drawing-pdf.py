"""Match native drawing dimensions to text on one exported A3 PDF page."""
import argparse
import hashlib
import json
import math
from pathlib import Path

import fitz


POINTS_PER_METER = 72 / 0.0254


def check_centerline(page, drawing, expected):
    bounds = drawing["view_bounds_m"]
    axis_y = page.rect.height - (bounds[1] + bounds[3]) / 2 * POINTS_PER_METER
    axis_mid = (bounds[0] + bounds[2]) / 2 * POINTS_PER_METER
    shaft_half = expected["Total"] / 2000 * POINTS_PER_METER * drawing.get("view_scale", 1)
    segments = []
    for path in page.get_drawings():
        for item in path["items"]:
            if (item[0] == "l" and abs(item[1].y - axis_y) < 0.7
                    and abs(item[2].y - axis_y) < 0.7):
                left, right = sorted((item[1].x, item[2].x))
                if right >= axis_mid - shaft_half - 20 and left <= axis_mid + shaft_half + 20:
                    segments.append((left, right, path.get("dashes", "[] 0")))
    if not segments:
        raise ValueError("No stroked shaft centerline in PDF.")
    segments.sort()
    left, right = segments[0][0], max(segment[1] for segment in segments)
    overhang = ((axis_mid - shaft_half - left) / POINTS_PER_METER * 1000,
                (right - axis_mid - shaft_half) / POINTS_PER_METER * 1000)
    if any(not 2.95 <= value <= 5.05 for value in overhang):
        raise ValueError(f"Shaft centerline extensions outside 3–5 mm: {overhang}")
    if not any(not dash.startswith("[]") for _, _, dash in segments):
        if len(segments) < 5 or max(b[0] - a[1] for a, b in zip(segments, segments[1:])) > 20:
            raise ValueError("Cannot confirm dash-dot centerline coverage.")
        lengths = [end - start for start, end, _ in segments]
        if max(lengths) < 2 * min(lengths):
            raise ValueError("Cannot distinguish long and short centerline strokes.")
    return overhang


def crosses_box(start, end, box):
    # Clip the segment against the interior, rejecting glyph strokes and arrow tips
    # that are wholly inside the text bounds or only enter at one end.
    low, high = 0.0, 1.0
    for origin, delta, minimum, maximum in (
        (start.x, end.x - start.x, box.x0, box.x1),
        (start.y, end.y - start.y, box.y0, box.y1),
    ):
        if not delta:
            if not minimum < origin < maximum:
                return False
            continue
        enter, leave = sorted(((minimum - origin) / delta, (maximum - origin) / delta))
        low, high = max(low, enter), min(high, leave)
    return 0 < low < high < 1


def check_line_clearance(page, matches):
    strokes = [item[1:] for path in page.get_drawings() if path["type"] in {"s", "fs"}
               for item in path["items"] if item[0] == "l"]
    for row in matches:
        x0, y0, x1, y1 = row["bounds_pt"]
        box = fitz.Rect(x0 + 0.6, y0 + 0.6, x1 - 0.6, y1 - 0.6)
        if any(crosses_box(start, end, box) for start, end in strokes):
            raise ValueError(f"Drawing line crosses PDF dimension {row['id']}.")


def check_weights(page, drawing):
    strokes = [(item[1], item[2], path["width"] / POINTS_PER_METER * 1000)
               for path in page.get_drawings() if path["width"]
               for item in path["items"] if item[0] == "l"]
    bounds = drawing["view_bounds_m"]
    axis = page.rect.height - (bounds[1] + bounds[3]) / 2 * POINTS_PER_METER
    dimensions = {row["id"]: row for row in drawing["dimensions"]}

    def widths_at(x, y, horizontal):
        return [round(weight, 4) for a, b, weight in strokes
                if (abs(a.y - y) < 0.65 and abs(b.y - y) < 0.65
                    and min(a.x, b.x) < x < max(a.x, b.x))] if horizontal else [
                    round(weight, 4) for a, b, weight in strokes
                    if abs(a.x - x) < 0.65 and abs(b.x - x) < 0.65
                    and min(a.y, b.y) < y < max(a.y, b.y)]

    def require_weight(label, samples, target):
        if not any(abs(value - target) <= 0.015 for value in samples):
            raise ValueError(f"{label}: expected {target} mm; plotted {samples}")
        return min(samples, key=lambda value: abs(value - target))

    total = dimensions["Total"]
    center_x, total_y, _ = total["position_m"]
    left = (center_x - total["millimeters"] / 2000 * drawing.get("view_scale", 1)) * POINTS_PER_METER
    measurements = {}
    for key, row in dimensions.items():
        if key.startswith("D"):
            center = row["position_m"][0] * POINTS_PER_METER
            radius = row["millimeters"] / 2000 * POINTS_PER_METER * drawing.get("view_scale", 1)
            for side, y in (("top", axis - radius), ("bottom", axis + radius)):
                measurements[f"{key}_{side}_outline"] = require_weight(
                    key, widths_at(center - 5, y, True), 0.5)
            measurements[f"{key}_dimension"] = require_weight(
                key, widths_at(center, axis + radius * 0.3, False), 0.25)
    py = page.rect.height - total_y * POINTS_PER_METER
    measurements["total_dimension"] = require_weight(
        "Total", widths_at(center_x * POINTS_PER_METER, py, True), 0.25)
    measurements["total_extension"] = require_weight(
        "Extension", widths_at(left, (py + axis) / 2, False), 0.25)
    axis_weights = [weight for a, b, weight in strokes if abs(a.y - axis) < 0.65
                    and abs(b.y - axis) < 0.65 and min(a.x, b.x) < left - 5 < max(a.x, b.x)]
    measurements["centerline"] = require_weight("Centerline", axis_weights, 0.25)
    return measurements


def rim_witness_overlaps(page, drawing):
    bounds = drawing["view_bounds_m"]
    axis = page.rect.height - (bounds[1] + bounds[3]) / 2 * POINTS_PER_METER
    strokes = [(item[1], item[2]) for path in page.get_drawings()
               if path["width"] and abs(path["width"] / POINTS_PER_METER * 1000 - 0.25) < 0.015
               for item in path["items"] if item[0] == "l"]
    overlaps = {}
    for row in drawing["dimensions"]:
        if not row["id"].startswith("D"):
            continue
        x = row["position_m"][0] * POINTS_PER_METER
        radius = row["millimeters"] / 2000 * POINTS_PER_METER * drawing.get("view_scale", 1)
        overlaps[row["id"]] = sum(
            abs(a.x - b.x) > 8 and min(a.x, b.x) - 1 < x < max(a.x, b.x) + 1
            and any(abs(a.y - y) < 0.65 and abs(b.y - y) < 0.65
                    for y in (axis - radius, axis + radius))
            for a, b in strokes)
    return overlaps


def check_pdf(pdf_path: Path, native_report: Path, core_plot=False):
    report = json.loads(native_report.read_text(encoding="utf-8"))
    if report["status"] != "passed":
        raise ValueError("Native drawing verification must pass first.")
    if not core_plot and hashlib.sha256(pdf_path.read_bytes()).hexdigest().upper() != report["pdf_sha256"]:
        raise ValueError("The PDF does not match the native run hash.")

    drawing = report["drawing"]
    with fitz.open(pdf_path) as document:
        if document.page_count != 1:
            raise ValueError("Expected one drawing sheet.")
        page = document[0]
        sheet = drawing["sheet_size_m"]
        if any(abs(actual - expected * POINTS_PER_METER) > 0.5
               for actual, expected in zip((page.rect.width, page.rect.height), sheet)):
            raise ValueError("PDF page and native sheet sizes differ.")
        weights = check_weights(page, drawing)
        overlaps = rim_witness_overlaps(page, drawing)
        if core_plot:
            return {"status": "passed", "page_count": 1, "line_weights_mm": weights,
                    "rim_witness_overlaps": overlaps}
        text = page.get_text()
        if any(label not in text for label in (drawing["material"], drawing["notice"])):
            raise ValueError("Missing material or validation notice in PDF.")
        if any(placeholder in text for placeholder in ("\u56fe\u6837\u540d\u79f0", "\u56fe\u6837\u4ee3\u53f7", "$PRPSHEET", "$PRP:")):
            raise ValueError("Unresolved drawing title block placeholder.")
        title = report["expected_title"]
        if any(title[field] not in text for field in ("drawing_name", "drawing_number", "material", "notice")):
            raise ValueError("Missing drawing identification.")
        # Value cell of the installed GB A3 title block, below the weight label.
        weight_cell = fitz.Rect(page.rect.width * 0.813, page.rect.height * 0.892,
                                page.rect.width * 0.839, page.rect.height * 0.922)
        if math.isclose(sheet[0], 0.420, abs_tol=0.001) and page.get_text(clip=weight_cell).strip():
            raise ValueError("Weight value cell must be empty.")
        words = page.get_text("words")
        overhang = check_centerline(page, drawing, report["expected_mm"])

        matches = []
        used = set()
        for dimension in drawing["dimensions"]:
            x, y, _ = dimension["position_m"]
            anchor = fitz.Point(x * POINTS_PER_METER, page.rect.height - y * POINTS_PER_METER)
            candidates = []
            for index, word in enumerate(words):
                label = word[4].lstrip("Øø⌀Φφ")
                try:
                    value = float(label)
                except ValueError:
                    continue
                if not math.isclose(value, dimension["millimeters"], rel_tol=0, abs_tol=0.001):
                    continue
                box = fitz.Rect(word[:4])
                distance = math.hypot((box.x0 + box.x1) / 2 - anchor.x,
                                      (box.y0 + box.y1) / 2 - anchor.y)
                if distance < 12:
                    candidates.append((index, box, word[4], distance))
            if len(candidates) != 1 or candidates[0][0] in used:
                raise ValueError(f"Cannot uniquely locate PDF text for {dimension['id']}.")
            index, box, label, distance = candidates[0]
            if any(box.intersects(fitz.Rect(row["bounds_pt"])) for row in matches):
                raise ValueError(f"Dimension text overlaps at {dimension['id']}.")
            used.add(index)
            matches.append({
                "id": dimension["id"],
                "numeric_text": label,
                "native_mm": dimension["millimeters"],
                "bounds_pt": tuple(box),
                "distance_pt": distance,
            })
        diameter_rows = [row["bounds_pt"][1] for row in matches if row["id"].startswith("D")]
        if max(diameter_rows) - min(diameter_rows) > 1:
            raise ValueError("Diameter labels are not aligned.")
        check_line_clearance(page, matches)
        return {"line_weights_mm": weights, "rim_witness_overlaps": overlaps, "centerline_overhang_mm": overhang, "line_clearance": "passed",
                "title_block_placeholders": 0, "weight_cell_empty": True, "status": "passed", "page_count": 1,
                "size_pt": (page.rect.width, page.rect.height), "dimensions": matches}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("native_report", type=Path)
    parser.add_argument("--core-plot", action="store_true")
    args = parser.parse_args()
    print(json.dumps(check_pdf(args.pdf, args.native_report, args.core_plot), ensure_ascii=True, indent=2))
