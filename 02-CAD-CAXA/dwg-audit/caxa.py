"""Launch one DWG copy and observe its CAXA window and the active COM document.
This probe sends no keystrokes, chooses no font, prints nothing and leaves the app open.
"""
from pathlib import Path
import shutil
import subprocess
import sys
import time

import pythoncom
import win32gui
import win32process


def probe_document():
    try:
        doc = pythoncom.GetActiveObject("CaxaDraft.Document")
        obj = doc.QueryInterface(pythoncom.IID_IDispatch)
        print("IDispatch", obj.GetTypeInfoCount(), flush=True)
    except pythoncom.com_error as err:
        print(str(err), flush=True)


def record_windows(pid):
    def record(hwnd, _):
        if win32process.GetWindowThreadProcessId(hwnd)[1] != pid or not win32gui.IsWindowVisible(hwnd):
            return
        names = []

        def collect(child, _):
            if win32gui.IsWindowVisible(child):
                text = win32gui.GetWindowText(child)
                if text:
                    names.append(text)

        win32gui.EnumChildWindows(hwnd, collect, None)
        print(hwnd, win32gui.GetClassName(hwnd), win32gui.GetWindowText(hwnd), names[:25], flush=True)

    win32gui.EnumWindows(record, None)


def launch(source, out, exe):
    if not source.is_file() or source.suffix.lower() != ".dwg" or not exe.is_file():
        raise ValueError("Expected an existing DWG and CAXA executable")
    running = subprocess.check_output(["tasklist", "/FI", "IMAGENAME eq " + exe.name])
    if exe.name.lower().encode() in running.lower():
        raise RuntimeError("CAXA already listed, check before starting a new instance")
    out.mkdir(parents=True, exist_ok=False)
    copy = out / "input.dwg"
    shutil.copyfile(source, copy)
    if source.read_bytes() != copy.read_bytes():
        raise ValueError("Copy mismatch")
    proc = subprocess.Popen([exe, copy], cwd=exe.parent)
    print(proc.pid, flush=True)
    (out/"pid.txt").write_text(str(proc.pid), encoding="ascii")
    for delay in (5, 10, 15, 30):
        time.sleep(delay)
        record_windows(proc.pid)
        probe_document()
        if proc.poll() is not None:
            break


if __name__ == "__main__":
    launch(*(Path(arg).resolve() for arg in sys.argv[1:]))
