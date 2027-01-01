"""Acceptance fixture, independent of the model adapter. Run from repo root."""
import json
from pathlib import Path
import sys


def read(path):
    return json.loads(path.read_text("utf-8-sig"))


a = Path("08-Projects/D002-API闭环/design-gate/example-15-1")
b = Path("08-Projects/T002-shaft-beta")
legacy = read(a/"model-02-final-readback.json")
for name in sys.argv[1:]:
    for folder in a, b:
        run = folder/"runs"/name
        r = read(run/"native/readback.json")
        v = read(run/"volume.json")
        part = read(folder/"part.json")
        if not (v["passes"] and r["body_count"] == 1 and r["feature_errors"] == 0 and
                r["rebuild_passed"] and len(r["segments"]) == len(part["segments"]) and
                len(r["keyways"]) == len(part["slots"]) and len(r["holes"]) == len(part["holes"])):
            raise ValueError(run)
        if folder == a:
            for key, value in legacy.items():
                if key == "volume_mm3":
                    # Binary floating point roundoff is reported separately.
                    print("legacy raw volume delta", r[key]-value)
                    if round(r[key], 6) != round(value, 6):
                        raise ValueError(key)
                elif r[key] != value:
                    raise ValueError((key,r[key],value))
            print("legacy fields", len(legacy), "match at 6 volume decimals")
        else:
            target = read(folder/"expected.json")["volume_mm3"]
            delta = abs(r["high_accuracy_volume_mm3"] - target)
            if delta > target * 2e-6:
                raise ValueError(delta)
            print("manual baseline", target, "delta", delta)
        print(name, part["id"], r["envelope_mm"], r["feature_count"], v)
