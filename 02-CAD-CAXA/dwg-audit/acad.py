"""Inspect a copy in Simplified Chinese AutoCAD 2023 Core Console. No changes to the source."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(source, out, exe):
    if not source.is_file() or source.suffix.lower() != ".dwg" or not exe.is_file():
        raise ValueError("Need an existing DWG and accoreconsole.exe")
    out.mkdir(parents=True, exist_ok=False)
    initial = digest(source)
    dwg = out / "input.dwg"
    shutil.copyfile(source, dwg)
    if digest(dwg) != initial:
        raise ValueError("Copy mismatch")
    script = out / "audit.scr"
    # Print the raw A2 drawing window in mm at 1:1. Decline page setup changes.
    # The final Y confirms discarding in-memory changes at QUIT in this build.
    script.write_text(f"""(princ (list (getvar "ACADVER") (getvar "CTAB") (getvar "EXTMIN") (getvar "EXTMAX") (getvar "LWDEFAULT")))
(foreach f '("txt.shx" "bigfont.shx" "gdt.shx") (print (list "FONT" f (findfile f))))
(setq sel (ssget "_X" '((410 . "Model"))) idx 0)
(repeat (sslength sel) (setq item (entget (ssname sel idx)) idx (1+ idx)) (print (list "ENTITY" (cdr (assoc 5 item)) (cdr (assoc 0 item)) (cdr (assoc 8 item)))))
_.DXFOUT
"{out}/model.dxf"
16
_.-PLOT
_Y

DWG To PDF.pc3
ISO full bleed A2 (594.00 x 420.00 毫米)
_M
_L
_N
_W
0,0
594,420
1=1
0,0
_N
.
_Y
_As
"{out}/A2.pdf"
_N
_Y
_.QUIT
_Y
""", encoding="utf-8-sig")
    cmd = [str(exe), "/i", str(dwg), "/s", str(script), "/l", "en-US"]
    started = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    with (out / "core.bin").open("wb") as stream:
        proc = subprocess.Popen(cmd, cwd=out, stdout=stream, stderr=subprocess.STDOUT)
        try:
            proc.wait(timeout=240)
        except subprocess.TimeoutExpired:
            proc.kill()  # only this child
            proc.wait()
            raise
        finally:
            stream.flush()
            log = (out / "core.bin").read_bytes().decode("utf-16le", "replace")
            (out / "console.log").write_text(log.replace("\r\r\n", "\n").replace("\r\n", "\n"),
                                             encoding="utf-8", newline="\n")
            status = dict(start=started, pid=proc.pid, exit=proc.returncode, source=initial,
                          source_after=digest(source), copy_after=digest(dwg))
            (out / "status.json").write_text(json.dumps(status, indent=2), encoding="utf-8")
            print(status)
    if proc.returncode or status["source_after"] != initial or status["copy_after"] != initial:
        raise RuntimeError("Unexpected exit or changed bytes. See status.json.")
    if not (out / "A2.pdf").read_bytes().startswith(b"%PDF-") or not (out / "model.dxf").stat().st_size:
        raise RuntimeError("Output missing")
    if "未知命令" in log or "有效打印区域" not in log or '"ENTITY"' not in log:
        raise RuntimeError("Check localized prompts and console.log")


if __name__ == "__main__":
    run(*(Path(arg).resolve() for arg in sys.argv[1:]))
