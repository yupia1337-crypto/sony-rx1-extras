"""Bridge for the Windows window. Wheel commands return a state code. Archive jobs stream JSON events."""
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys

import rx1


def record_status(path):
    if not path.is_file():
        return "missing"
    try:
        return "valid" if rx1.iso.valid_record(json.loads(path.read_text("utf8"))) else "invalid"
    except (OSError, ValueError):
        return "invalid"


def environment():
    deps = rx1.dependencies()
    from usb.backend import libusb0, libusb1
    if libusb1.get_backend() is None and libusb0.get_backend() is None:
        return "library", None
    return rx1.camera_presence(), deps


def handle(action, path):
    if action not in ("probe", "status", "apply", "restore"):
        return "failed"
    presence, deps = environment()
    if action == "probe" or presence != "connected":
        return presence
    with rx1.single_instance(path.parent):
        rec = record_status(path)
        if action == "restore" and rec != "valid":
            return "record"
        if action == "apply" and rec == "invalid":
            return "record"
        result = rx1.execute(action, path, deps)
        rec = record_status(path)
        if result in ("active", "incomplete") and rec != "valid":
            return "active_alone" if result == "active" else "record"
        if result == "original" and rec == "invalid":
            return "record"
        return result


def classify(error):
    msg = str(error).lower()
    if isinstance(error, (ImportError, ModuleNotFoundError)) or "follow readme" in msg:
        return "files"
    if "expected a dsc-rx1" in msg or "expected firmware" in msg:
        return "model"
    if "timed out" in msg or isinstance(error, subprocess.TimeoutExpired):
        return "timeout"
    if isinstance(error, FileExistsError) or "wrong trial" in msg:
        return "record"
    if isinstance(error, PermissionError):
        return "locked"
    if "usb" in type(error).__name__.lower() or "no backend" in msg:
        return "driver"
    if "another sony" in msg or "disconnect other" in msg:
        return "multiple"
    if "unexpected rx1 setting" in msg or "preflight" in msg:
        return "settings"
    if "unexpected" in msg or "mapping changed" in msg or "layout" in msg:
        return "layout"
    return "failed"


if __name__ == "__main__":
    path = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "sony-rx1-extras" / "pending.json"
    if sys.argv[1:] in (["backup"], ["extract"]):
        from tools.archive_ui import run
        sys.exit(run(sys.argv[1], path.parent, environment, classify))
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        try:
            result = handle(sys.argv[1], path)
        except (Exception, SystemExit) as error:
            result = classify(error)
    print("RX1/" + result)
