"""Entry point for the portable app. Demo and check never open a camera."""
from pathlib import Path
import runpy
import sys

root = Path(__file__).resolve().parent
if sys.argv[1:] == ["demo"]:
    sys.path.insert(0, str(root / "wheel"))
    runpy.run_path(str(root / "wheel" / "demo.py"), run_name="__main__")
else:
    runpy.run_path(str(root / "rx1.py"), run_name="__main__")
    if sys.argv[1:] == ["check"]:
        from usb.backend import libusb0, libusb1
        if libusb1.get_backend() is None and libusb0.get_backend() is None:
            print("USB: libusb not found. See docs/build.en.md before connecting a camera.")
            print("电脑尚未找到 libusb。连接相机前请查看 docs/build.md。")
        else:
            print("USB: libusb available. Camera not accessed. / 已找到 libusb，未连接相机。")
