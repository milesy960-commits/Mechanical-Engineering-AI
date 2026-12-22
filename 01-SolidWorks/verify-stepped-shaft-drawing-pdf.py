"""Match native drawing dimensions to text on one exported A3 PDF page."""
import argparse
import hashlib
import json
import math
from pathlib import Path

import fitz


POINTS_PER_METER = 72 / 0.0254


def check_pdf(pdf_path: Path, native_report: Path):
    report = json.loads(native_report.read_text(encoding="utf-8"))
    if report["status"] != "passed":
        raise ValueError("Native drawing verification must pass first.")
    if hashlib.sha256(pdf_path.read_bytes()).hexdigest().upper() != report["pdf_sha256"]:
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
        text = page.get_text()
        if any(label not in text for label in (drawing["material"], drawing["notice"])):
            raise ValueError("Missing material or validation notice in PDF.")
        words = page.get_text("words")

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
        return {"status": "passed", "page_count": 1,
                "size_pt": (page.rect.width, page.rect.height), "dimensions": matches}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("native_report", type=Path)
    args = parser.parse_args()
    print(json.dumps(check_pdf(args.pdf, args.native_report), ensure_ascii=True, indent=2))
