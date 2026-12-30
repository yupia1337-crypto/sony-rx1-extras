"""Exercise the public wheel logic with a synthetic RX1 and a temporary journal."""
from pathlib import Path
from tempfile import TemporaryDirectory
from test_all_modes import Table
from rx1_all_modes import run
from iso_step import target_iso, FIXED_ISOS

if __name__ == "__main__":
    cam = Table()
    with TemporaryDirectory() as directory:
        record = Path(directory) / "pending.json"
        for action in ("status", "test", "status", "restore", "status"):
            run(cam, cam, action, record)
    for current in (400, 500, "AUTO"):
        print(current, "->", target_iso(current, FIXED_ISOS, 1))
