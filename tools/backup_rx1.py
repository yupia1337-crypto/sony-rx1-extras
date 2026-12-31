"""Back up the original RX1 application partition, then extract offline."""
import argparse
import os
from pathlib import Path
import shutil
import sys
import tempfile
from datetime import datetime

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import rx1
from tools import unpack

VERSION = "0.01.01"
BACKUP_PRODUCTS = ("0080812110", "0080812147")
PARTITION = "/dev/nflasha8"
MIB = 1024 * 1024
REFERENCE = 95 * MIB  # Observed on J1. Not a size guarantee for other bodies.
MAX_INPUT = 256 * MIB


def backup_session(sony, usb):
    """Check the body for a file read only. Wheel operations keep their own gate."""
    def check_body(body):
        info = sony.SonyExtCmdCamera(body).getCameraInfo()
        print(f"机型 / Model {info.modelName!r}  产品 / Product {info.modelCode!r}", flush=True)
        if info.modelName != "DSC-RX1" or info.modelCode not in BACKUP_PRODUCTS:
            raise ValueError("备份仅支持 DSC-RX1 / Expected DSC-RX1 " + " / ".join(BACKUP_PRODUCTS))
        version_reader = sony.SonyUpdaterCamera(body)
        version_reader.init()
        version = version_reader.getFirmwareVersion()[0]
        print(f"固件 / Firmware {version!r}", flush=True)
        if version != "1.00":
            raise ValueError("备份仅支持固件 1.00 / Expected firmware 1.00")

    return rx1.checked_session(sony, usb, check_body)


class Receiver:
    def __init__(self, file, progress=None):
        self.file = file
        self.progress = progress
        self.count = 0
        self.next_update = MIB

    def write(self, data):
        if self.count + len(data) > MAX_INPUT:
            raise ValueError("读取超出 256 MiB 上限 / Read exceeds 256 MiB limit")
        n = self.file.write(data)
        if n != len(data):
            raise OSError("本地文件写入不完整 / Short local write")
        self.count += n
        if self.count >= self.next_update:
            if self.progress:
                self.progress("read", done=self.count)
            print(f"已接收 / Received {self.count / MIB:.1f} MiB", flush=True)
            self.next_update = self.count + 4 * MIB
        return n


def read_application(cam, sink):
    dev = getattr(cam, "dev", None)
    if dev is None or dev.driver.getId() != (0x054C, 0x0336):
        return cam.readFile(PARTITION, sink)
    # On PID 0336 PMCA already reads a standalone header (minSize=0).
    # Its separate SenserMinSize mask still asks for an extra 512-byte
    # read after every aligned chunk, discarding actual RX1 payload on
    # Windows. Set the probe threshold above every chunk for this one
    # read. PMCA keeps its original 32 KiB chunks and 1 MiB frames.
    previous = dev.SenserMinSize
    if previous != 512 or dev.SenserChunkSize != 32768:
        raise RuntimeError("未识别的 USB 分块参数 / Unexpected PMCA transfer settings")
    try:
        dev.SenserMinSize = 2 * dev.SenserChunkSize
        return cam.readFile(PARTITION, sink)
    finally:
        dev.SenserMinSize = previous


def backup(session, destination, progress=None):
    destination.mkdir(exist_ok=True, parents=True)
    if shutil.disk_usage(destination).free < MAX_INPUT + unpack.LIMIT + 16 * MIB:
        raise OSError("请预留 336 MiB 空间 / Reserve 336 MiB of disk space")
    print("正在连接，请勿拔线 / Connecting, keep USB connected", flush=True)
    with session as cam:
        run = Path(tempfile.mkdtemp(prefix=datetime.now().strftime("backup-%Y%m%d-%H%M%S-"),
                                    dir=destination))
        partial = run / "application.img.part"
        raw = run / "application.img"
        print("本次目录 / Output", run, flush=True)
        if progress:
            progress("read", folder=str(run), done=0)
        with partial.open("xb") as stream:
            print("正在读取应用分区 / Reading application partition", flush=True)
            sink = Receiver(stream, progress)
            try:
                read_application(cam, sink)
            except Exception as exc:
                cause = exc.__cause__ or exc.__context__ or exc
                print(f"读取中断 / Transfer stopped at {sink.count:,} bytes "
                      f"({type(cause).__name__} {cause})", file=sys.stderr, flush=True)
                raise
            if sink.count == 0:
                raise ValueError("未收到分区数据 / Empty partition transfer")
            stream.flush()
            os.fsync(stream.fileno())
    if partial.stat().st_size != sink.count:
        raise OSError("本地文件长度与接收量不符 / Local file length differs from transfer")
    partial.rename(raw)
    if progress:
        progress("saved", done=sink.count)
    print("原始读回 / Raw transfer", raw, sink.count, "bytes", flush=True)
    with raw.open("rb") as stream:
        if stream.read(4) != b"TPZL":
            raise ValueError("分区开头不是 TPZL，已保留原始读回 / Unexpected header, raw data kept")
    print("相机会话已结束，开始离线解包 / Camera session closed. Extracting offline.", flush=True)
    out, report = unpack.collect(raw, run, progress) if progress else unpack.collect(raw, run)
    ok = sum(item["status"] == "ok" for item in report.values())
    lines = [
        f"DSC-RX1  {PARTITION}  TPZL  {sink.count:,} bytes",
        f"成功提取 / Extracted {ok}/{len(report)}",
        f"明细 / Report  {out.name}/report.json",
    ]
    if sink.count != REFERENCE:
        lines.append("与 J1 样本的 95 MiB 不同，请复核分区长度 / Size differs from J1, check length")
    for name, item in report.items():
        origin = item.get("source") or ", ".join(item.get("sources", []))
        lines.append(f'{name}  {item["status"]}  {origin}')
    summary = "\n".join(lines) + "\n"
    (run / "summary.txt").write_text(summary, encoding="utf-8-sig")
    print(summary, "结果目录 / Output", run)
    print("打开 summary.txt 查看清单 / Open summary.txt for the file list")
    if progress:
        progress("result", report=report, folder=str(run), size=sink.count)
    return 0 if ok == len(report) and sink.count == REFERENCE else 2


def dependencies():
    portable = ROOT / "dist" / "RX1"
    embedded = Path(sys.executable).resolve().parent == (portable / "runtime").resolve()
    deps = rx1.dependencies(portable if embedded else ROOT)
    from usb.backend import libusb0, libusb1
    local = ROOT / "build" / "backup-usb" / "libusb_package" / "libusb-1.0.dll"
    # Preserve the system's PyUSB backend before trying a private fallback DLL.
    backend = libusb1.get_backend() or libusb0.get_backend()
    if backend is None and local.is_file():
        backend = libusb1.get_backend(find_library=lambda _: str(local))
    if backend is None:
        raise RuntimeError("缺少 libusb 运行库 / Missing libusb runtime. See docs/use.md")
    return deps


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Local libraries only, no camera")
    args = parser.parse_args()
    print("RX1 Backup", VERSION, "· Unpack", unpack.VERSION, flush=True)
    if sys.platform != "win32":
        raise RuntimeError("请在 Windows 上运行 / Windows required")
    deps = dependencies()
    if args.check:
        print("本地依赖就绪，未连接相机 / Local dependencies OK, camera not accessed")
        return 0
    folder = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "sony-rx1-extras"
    with rx1.single_instance(folder):
        status = rx1.camera_presence()
        if status != "connected":
            raise RuntimeError({
                "absent": "未检测到相机，请检查电源和数据线 / Camera not detected",
                "driver": "请检查 USB 驱动，见 docs/use.md / Check the USB driver",
                "mode": "请连接初代 DSC-RX1 并选择海量存储器 / Select Mass Storage on a DSC-RX1",
                "multiple": "只连接一台索尼相机 / Connect only one Sony camera",
            }.get(status, "Windows 设备检查失败 / Device check failed"))
        sony, usb, _ = deps
        return backup(backup_session(sony, usb), ROOT / "research-output")


if __name__ == "__main__":
    try:
        code = main()
    except (Exception, KeyboardInterrupt) as error:
        print("已停止 / Stopped", type(error).__name__, error, file=sys.stderr)
        print("如有 .part 文件，本次备份未完成。已有 .img 可留作离线复查。"
              " / .part is incomplete. Keep any .img for offline inspection.", file=sys.stderr)
        code = 1
    sys.exit(code)
