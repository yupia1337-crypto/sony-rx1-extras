"""Sony DSC-RX1 rear control wheel. No default write action."""
import argparse
from contextlib import contextmanager
from pathlib import Path
import os
import subprocess
import sys
import time

from wheel import rx1_all_modes as iso

ROOT = Path(__file__).resolve().parent


def camera_presence():
    command = r"""
    $ErrorActionPreference='Stop'
    $sony = @(Get-PnpDevice -PresentOnly | Where-Object { $_.InstanceId -like 'USB\VID_054C*' })
    if (!$sony.Count) { exit 2 }
    if ($sony.Count -ne 1) { exit 3 }
    if ($sony[0].InstanceId -notlike 'USB\VID_054C&PID_052C\*') { exit 4 }
    if ($sony[0].Status -ne 'OK') { exit 5 }
    $svc = Get-PnpDeviceProperty -InstanceId $sony[0].InstanceId -KeyName 'DEVPKEY_Device_Service' -ErrorAction SilentlyContinue
    if ($svc.Data -eq 'USBSTOR') { exit 5 }
    if ($sony[0].FriendlyName -ne 'DSC-RX1') { exit 4 }
    """
    result = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
                            timeout=25, creationflags=subprocess.CREATE_NO_WINDOW)
    return {0:"connected", 2:"absent", 3:"multiple", 4:"mode", 5:"driver"}.get(result.returncode,"windows")


def check_camera():
    iso.require(camera_presence() == "connected", "Expected one connected DSC-RX1 in MSC mode")


@contextmanager
def single_instance(folder):
    import msvcrt
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "wheel.lock").open("a+b") as handle:
        handle.seek(0)
        msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        try:
            yield
        finally:
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)


def dependencies(root=ROOT):
    # Let a local libusb runtime work without editing the system PATH.
    lib = root / "runtime" / "libusb-1.0.dll"
    if sys.platform == "win32" and lib.is_file():
        from usb.backend import libusb1
        libusb1.get_backend(find_library=lambda _: str(lib))
    for name, entry in (("Sony-PMCA-RE", "pmca/usb/sony.py"),
                        ("sony-rx1-ram-unlock", "rx1_ram_unlock.py")):
        folder = root / "deps" / name
        if not (folder / entry).is_file():
            raise RuntimeError(f"Missing {name}. Follow README setup.")
        sys.path.insert(0, str(folder))
    from pmca.usb import sony
    from pmca.usb.driver.generic import libusb
    import rx1_ram_unlock as upstream
    iso.require(upstream.PGD_0080812110 == 0x82400000, "Unexpected RX1 layout")
    for symbol in ("ArmPgdWalker", "check_rx1_0080812110"):
        iso.require(callable(getattr(upstream, symbol, None)), f"Missing upstream {symbol}")
    return sony, libusb, upstream


def wait_one(context, select, timeout=20):
    deadline = time.monotonic() + timeout
    while True:
        items = [d for d in context.listDevices(0x054C) if select(d)]
        iso.require(len(items) <= 1, "Disconnect other Sony devices.")
        if items:
            return items[0]
        if time.monotonic() >= deadline:
            raise RuntimeError("Timed out waiting for camera. Keep the recovery record.")
        time.sleep(0.4)


def camera_session(sony, usb, upstream):
    return checked_session(sony, usb, upstream.check_rx1_0080812110)


@contextmanager
def checked_session(sony, usb, check_body):
    msc = usb.MscContext()
    service = usb.VendorSpecificContext()
    devices = list(msc.listDevices(0x054C))
    iso.require(len(devices) == 1 and devices[0].idProduct == 0x052C,
                "Connect one DSC-RX1 in Mass Storage mode.")
    iso.require(not any(sony.isSonySenserCamera(d) for d in service.listDevices(0x054C)),
                "Another Sony camera is in service mode.")
    body = sony.SonyMscExtCmdDevice(msc.openDevice(devices[0]))
    check_body(body)
    switch = sony.SonySenserAuthDevice(body.driver)
    switch.start()
    switch.authenticate()
    handle = wait_one(service, sony.isSonySenserCamera)
    device = sony.SonySenserDevice(service.openDevice(handle))
    session = sony.SonySenserAuthDevice(device.driver)
    session.start()
    try:
        session.authenticate()
        yield sony.SonySenserCamera(device)
    finally:
        session.stop()
        wait_one(msc, lambda d: d.idProduct == 0x052C)
        print("Camera returned to USB mass storage.")


@contextmanager
def camera(sony, usb, upstream):
    with camera_session(sony, usb, upstream) as cam:
        yield cam, upstream.ArmPgdWalker(cam, upstream.PGD_0080812110, check_tables=True)


def execute(action, path, deps):
    if action == "restore":
        iso.require(path.is_file(), f"No pending record at {path}")
    with camera(*deps) as (cam, walker):
        result = iso.run(cam, walker, {"apply": "test", "status": "status", "restore": "restore"}[action], path)
        if action == "apply":
            result = iso.run(cam, walker, "status", path)
            iso.require(result == "active", "Wheel activation not confirmed")
        return "restored" if action == "restore" else result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["check", "status", "apply", "restore"])
    args = parser.parse_args()
    deps = dependencies()
    if args.action == "check":
        print("Python dependencies imported. Camera and USB driver not tested.")
        return
    path = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "sony-rx1-extras" / "pending.json"
    print(f"Recovery record: {path}", flush=True)
    iso.require(sys.platform == "win32", "Camera operations require Windows.")
    with single_instance(path.parent):
        check_camera()
        execute(args.action, path, deps)


if __name__ == "__main__":
    try:
        main()
    except (Exception, KeyboardInterrupt) as error:
        print(f"Stopped: {type(error).__name__}: {error}", file=sys.stderr)
        print("Keep pending.json. Check status before retrying. Use restore for an incomplete trial.",
              file=sys.stderr)
        sys.exit(1)
