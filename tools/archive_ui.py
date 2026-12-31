"""Local desktop job events. Offline extraction never calls the USB provider."""
from contextlib import redirect_stdout, redirect_stderr
import io
import json
import os
from pathlib import Path
import sys
import zipfile

import rx1
from tools import backup_rx1, unpack


def run(action, home, environment, classify):
    output = sys.stdout
    destination = home / "research-output"
    phase = "connect" if action == "backup" else "scan"
    saved = False

    def send(stage, **fields):
        nonlocal phase, saved
        phase = stage
        if stage == "saved":
            saved = True
        if stage == "result":
            report = fields.pop("report")
            fields["kind"] = next(iter(report.values()))["input"]
            fields["rows"] = [
                dict(name=name, status=item["status"].split(" / ")[0],
                     zh=item["purpose"]["zh"], en=item["purpose"]["en"])
                for name, item in report.items()
            ]
        print(json.dumps(dict(stage=stage, **fields)), file=output, flush=True)

    with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
        try:
            if action == "extract":
                source = os.environ.get("RX1_EXTRACT_PATH")
                if not source:
                    raise FileNotFoundError()
                source = Path(source).resolve(strict=True)
                if not (source.is_dir() or source.is_file()):
                    raise FileNotFoundError()
                send("scan")
                folder, report = unpack.collect(source, destination, send)
                send("result", folder=str(folder), report=report)
            elif action == "backup":
                send("connect")
                status, deps = environment()
                if status != "connected":
                    send("error", code=status)
                    return 1
                sony, usb, _ = deps
                with rx1.single_instance(home):
                    backup_rx1.backup(backup_rx1.backup_session(sony, usb), destination, send)
            else:
                raise ValueError("Unsupported action")
            return 0
        except (Exception, SystemExit) as exc:
            code = classify(exc)
            if saved:
                code = "saved_error"
            elif phase == "read":
                code = "interrupted"
            elif isinstance(exc, FileNotFoundError):
                code = "missing_input"
            elif isinstance(exc, OSError) and (exc.errno == 28 or "336 MiB" in str(exc)):
                code = "space"
            elif action == "extract":
                code = "format" if isinstance(exc, (ValueError, zipfile.BadZipFile, EOFError,
                                                     NotImplementedError, RuntimeError)) else "file_io"
            elif isinstance(exc, ValueError):
                code = "model"
            send("error", code=code)
            return 1
