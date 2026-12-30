"""Summarize the two uninterrupted native drawing runs from their raw logs."""
import csv
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parents[1]
PLAN = json.loads((PROJECT / "leader-plan.json").read_text(encoding="utf8"))
TARGETS = {t["id"]: t for t in PLAN["targets"]}


def read(path):
    return path.read_text(encoding="utf-8-sig")


def main():
    items, files, stages, processes = [], [], [], []
    reference = None
    for name in ("run-A", "run-B"):
        run = PROJECT / "review-09" / name
        process = read(run / "solidworks-process.log")
        pid = re.search(r"本次启动 PID=(\d+)", process)[1]
        if "运行前已存在 0" not in process or f"已退出 PID={pid} " not in process or pid in processes:
            raise ValueError(process)
        processes.append(pid)
        logs = sorted((run / "stages").glob("*/run.log"))
        if len(logs) != 15:
            raise ValueError(logs)
        for path in logs:
            data = read(path)
            stages.append([name, pid, path.parent.name, data.splitlines()[-1]])
            if "VIEW MOVED" in data and "LeftViewProbe" not in str(path):
                raise ValueError(path)
        for path in sorted(run.glob("D002-15-1.*")):
            files.append([name, path.name, path.stat().st_size, hashlib.sha256(path.read_bytes()).hexdigest()])
        for phase, stage in [("REBUILT","12-PrintLayoutFix"), ("REOPEN","13-ExportFinalProbe")]:
            data = read(run / "stages" / stage / "run.log")
            if f"GEOMETRY END {phase} failures=0" not in data or "GEOMETRY FAIL" in data:
                raise ValueError(stage)
            if phase=="REOPEN" and data!=read(run / "run.log"):
                raise ValueError("Package log differs from export")
            points = {}
            for key, xs, ys in re.findall(r"PASS LANDING (\S+) .*? tip_mm=([\d.]+),([\d.]+)",data):
                t = TARGETS[key]
                x,y = float(xs),float(ys)
                if key in points:
                    raise ValueError(key)
                points[key] = (x,y)
                items.append([name,phase,key,t["caption"],t["kind"],t["segment"],xs,ys])
            if points.keys()!=TARGETS.keys() or reference is not None and points!=reference:
                raise ValueError("Incomplete or inconsistent tips")
            reference = points
            checks=re.findall(r"GEOMETRY PASS (?:DATUM |SYMMETRY ).*?dx_mm=([\d.]+)",data)
            if len(checks)!=6 or any(map(float,checks)):
                raise ValueError(checks)
    if len(files)!=8:
        raise ValueError(files)
    for file,header,rows in [
        ("landings","run phase target caption kind segment x_mm y_mm",items),
        ("files","run file bytes sha256",files),
        ("stages","run pid stage last_line",stages)]:
        with (ROOT/(file+".tsv")).open("w",encoding="utf8",newline="") as fp:
            writer=csv.writer(fp,delimiter="\t",lineterminator="\n")
            writer.writerow(header.split())
            writer.writerows(rows)
    print("PIDs", *processes, "stages", len(stages), "landing checks",len(items))


if __name__=="__main__":
    main()

