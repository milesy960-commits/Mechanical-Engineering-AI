"""Independent volume integration for the featured stepped-shaft input."""
import argparse
import json
import math
from pathlib import Path


def integrate(function, left, right, tolerance=1e-8):
    def simpson(a, b, fa, fm, fb):
        return (b - a) * (fa + 4 * fm + fb) / 6

    def refine(a, b, fa, fm, fb, whole, error, remaining):
        m = (a + b) / 2
        fl, fr = function((a + m) / 2), function((m + b) / 2)
        ls = simpson(a, m, fa, fl, fm)
        rs = simpson(m, b, fm, fr, fb)
        delta = ls + rs - whole
        if abs(delta) <= 15 * error or remaining == 0:
            return ls + rs + delta / 15
        return (refine(a, m, fa, fl, fm, ls, error / 2, remaining - 1)
                + refine(m, b, fm, fr, fb, rs, error / 2, remaining - 1))

    fa, fm, fb = function(left), function((left + right) / 2), function(right)
    return refine(left, right, fa, fm, fb, simpson(left, right, fa, fm, fb), tolerance, 28)


def expected_volume(base, features):
    segments = base["segments"]
    radii = [s["diameter_mm"] / 2 for s in segments]
    length = base["total_length_mm"]
    volume = 0
    for index, segment in enumerate(segments):
        left, right = segment["start_x_mm"], segment["end_x_mm"]
        radius = radii[index]
        fillets = []
        for fillet in features["shoulder_fillets"]:
            x, r = fillet["x_mm"], fillet["radius_mm"]
            if x == left and index > 0 and radii[index - 1] > radius:
                adjacent = radii[index - 1]
                reach = math.sqrt(r*r - max(0, r - (adjacent - radius))**2)
                fillets.append((x, x + reach, r))
            if x == right and index + 1 < len(radii) and radii[index + 1] > radius:
                adjacent = radii[index + 1]
                reach = math.sqrt(r*r - max(0, r - (adjacent - radius))**2)
                fillets.append((x, x - reach, r))
        chamfers = [(0 if c["end"] == "left" else length, c["distance_mm"])
                    for c in features["end_chamfers"]
                    if (c["end"] == "left" and left == 0) or (c["end"] == "right" and right == length)]
        slots = [k for k in features["keyways"] if k["segment"] == index + 1]
        points = {left, right}
        for _, tangent, _ in fillets:
            points.add(tangent)
        for end, size in chamfers:
            points.add(size if end == 0 else length - size)
        for slot in slots:
            a, b, half = slot["start_x_mm"], slot["end_x_mm"], slot["width_mm"] / 2
            points.update((a, b, b - half))
            if slot["form"] == "A":
                points.add(a + half)

        def area(x):
            outside = radius
            for shoulder, tangent, r in fillets:
                if abs(x - shoulder) <= abs(tangent - shoulder):
                    outside += r - math.sqrt(max(0, r * r - (x - tangent) ** 2))
            for end, size in chamfers:
                outside -= max(0, size - abs(x - end))
            result = math.pi * outside**2
            for slot in slots:
                a, b, half = slot["start_x_mm"], slot["end_x_mm"], slot["width_mm"] / 2
                if not a <= x <= b:
                    continue
                delta = max(x - (b - half), (a + half) - x if slot["form"] == "A" else 0, 0)
                floor = radius - slot["depth_mm"]
                if floor >= outside:
                    continue
                z = min(math.sqrt(max(0, half**2 - delta**2)), math.sqrt(outside**2 - floor**2))
                # Integral of the circular surface above the flat keyway floor, from -z to +z.
                result -= (z * math.sqrt(outside**2 - z**2)
                           + outside**2 * math.asin(z / outside) - 2 * floor * z)
            return result

        stations = sorted(points)
        volume += sum(integrate(area, a, b) for a, b in zip(stations, stations[1:]))
    for hole in features["left_end_holes"]:
        if hole["kind"] == "threaded":
            r = hole["tap_drill_mm"] / 2
            tip = r / math.tan(math.radians(59))
            volume -= math.pi * r**2 * (hole["drill_total_depth_mm"] - 2 * tip / 3)
        else:
            volume -= math.pi * (hole["diameter_mm"] / 2)**2 * hole["depth_mm"]
    return volume


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("readback", type=Path)
    args = parser.parse_args()
    features = json.loads(args.input.read_text(encoding="utf-8-sig"))
    base = json.loads((args.input.parent / features["base"]).read_text(encoding="utf-8-sig"))
    result = json.loads(args.readback.read_text(encoding="utf-8-sig"))
    expected = expected_volume(base, features)
    measured = result.get("high_accuracy_volume_mm3", result["volume_mm3"])
    # Use a relative allowance for the CAD blend trim versus the ideal section integral.
    tolerance = 2e-6 * expected
    check = {"expected_volume_mm3": expected, "measured_volume_mm3": measured,
             "difference_mm3": measured - expected, "tolerance_mm3": tolerance,
             "passes": abs(measured - expected) <= tolerance}
    print(json.dumps(check, indent=2))
    return 0 if check["passes"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
