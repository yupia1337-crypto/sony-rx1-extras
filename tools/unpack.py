"""Collect RX1 research files from a directory, archive, TPZL partition or ext2 image."""
from pathlib import Path
import io
import json
import sys
import tarfile
import tempfile
import zipfile
import stat

if __package__:
    from .rx1_image import Ext2Image, decode_tpzl
else:
    # Embedded Python starts with an isolated search path.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from rx1_image import Ext2Image, decode_tpzl

ROOT = Path(__file__).resolve().parents[1]
VERSION = "0.02.01"
NAMES = (
    "libObj.so", "key_config.bin", "libMWF.so", "libSysDef.so",
    "libBizFw.so", "libInfraCameraProfile.so", "libbackup.so",
    "libosal_uipc.so", "libosal_utm.so", "dataflowInfraFramework.so",
    *(f"viewUnified{i}.so" for i in range(2, 9)),
)
LIMIT = 64 * 1024 * 1024
PURPOSE = {
    "libObj.so": {
        "zh": "静照输入分派、背盘映射、ISO 步进与设置请求",
        "en": "Still-view dispatch, wheel mapping, ISO stepping and setting requests",
    },
    "key_config.bin": {
        "zh": "原始按键与转轮索引",
        "en": "Key and wheel indexes",
    },
    "libMWF.so": {
        "zh": "相机对象消息编号、异步调用和数组长度",
        "en": "Camera object message IDs, asynchronous calls and array lengths",
    },
    "libSysDef.so": {
        "zh": "对象名称和类别，与 libMWF 对照",
        "en": "Object names and categories for cross-checking libMWF",
    },
    "libBizFw.so": {
        "zh": "框架消息等待与接收任务",
        "en": "Framework message waits and receiver tasks",
    },
    "libInfraCameraProfile.so": {
        "zh": "配置文件扫描与完成通知",
        "en": "Profile scanning and completion notifications",
    },
    "libbackup.so": {
        "zh": "设置读写接口与备份调用",
        "en": "Setting access and backup calls",
    },
    "libosal_uipc.so": {
        "zh": "进程间消息队列和回调登记",
        "en": "Interprocess queues and callback registration",
    },
    "libosal_utm.so": {
        "zh": "线程创建和子系统编号",
        "en": "Thread creation and subsystem IDs",
    },
    "dataflowInfraFramework.so": {
        "zh": "数据流消息转交与配置解析",
        "en": "Data flow handoff and settings interpretation",
    },
    "viewUnified2.so": {
        "zh": "两个代码段中的相机模型查询",
        "en": "Camera model queries across two code regions",
    },
    "viewUnified3.so": {
        "zh": "界面对模型的查询复核",
        "en": "UI model lookup review",
    },
    "viewUnified4.so": {
        "zh": "ISO 选择页、快速导览和对焦区域",
        "en": "ISO picker, Quick Navi and focus area controls",
    },
    "viewUnified5.so": {
        "zh": "界面同步消息发送调用",
        "en": "Synchronous message sends from the UI",
    },
    "viewUnified6.so": {
        "zh": "初始设置、设置复位和介质管理页面",
        "en": "Initial setup, reset and media management views",
    },
    "viewUnified7.so": {
        "zh": "保存拍摄参数到记忆位 1/2/3 的界面",
        "en": "Saving shooting parameters to memory slots 1/2/3",
    },
    "viewUnified8.so": {
        "zh": "界面模块覆盖对照",
        "en": "UI coverage control",
    },
}
SUPPORTED = (
    "Expected a directory, ZIP, TAR, TPZL partition backup or ext2 image / "
    "请选择目录、ZIP/TAR 压缩包、TPZL 应用分区备份或 ext2 镜像"
)


def _read_prefix(source: Path, size: int = 0x460) -> bytes:
    with source.open("rb") as stream:
        return stream.read(size)


def _looks_like_ext2_superblock(prefix: bytes) -> bool:
    """Recognise a damaged ext2 superblock whose magic was overwritten."""
    if len(prefix) < 0x430:
        return False
    blocks = int.from_bytes(prefix[0x404:0x408], "little")
    block_log = int.from_bytes(prefix[0x418:0x41C], "little")
    blocks_per_group = int.from_bytes(prefix[0x420:0x424], "little")
    inodes_per_group = int.from_bytes(prefix[0x428:0x42C], "little")
    return (
        0 < blocks
        and 0 <= block_log <= 6
        and 0 < blocks_per_group
        and 0 < inodes_per_group
    )


def collect(source, destination, progress=None):
    """Read only named regular files. Never use archive or image paths as output paths."""
    data = {}
    problems = {}
    details = {}
    origins = {}
    sources = {}

    def take(path, size, opener):
        display = str(path).replace("\\", "/")
        name = display.rsplit("/", 1)[-1]
        if name not in NAMES:
            return
        sources.setdefault(name, []).append(display)
        if name in data or name in problems:
            data.pop(name, None)
            problems[name] = "duplicate / 同名冲突"
            details.pop(name, None)
            return
        if not 0 < size <= LIMIT or size + sum(map(len, data.values())) > LIMIT:
            problems[name] = "invalid size / 大小异常"
            details[name] = f"size={size}, total limit={LIMIT}"
            origins[name] = display
            return
        with opener() as stream:
            content = stream.read(size + 1)
        if len(content) != size:
            raise ValueError("Incomplete file / 文件不完整: " + display)
        if name.endswith(".so") and (
            len(content) < 52 or content[:6] != b"\x7fELF\x01\x01"
            or content[16:20] != b"\x03\x00\x28\x00"
        ):
            problems[name] = "expected ARM ELF32 / 库格式不符"
            details[name] = "expected 32-bit little-endian ARM shared object header / 需要 32 位小端 ARM 共享库头"
            origins[name] = display
            return
        data[name] = content
        origins[name] = display

    def scan_ext2(image):
        if progress:
            progress("scan")
        for path, size, inode in image.iter_regular_files():
            if path.rsplit("/", 1)[-1] in NAMES:
                take(path, size, lambda inode=inode: io.BytesIO(image.read_file(inode)))

    if source.is_dir():
        kind = "directory"
        for path in sorted(source.rglob("*")):
            if path.name in NAMES and not path.is_symlink() and path.is_file():
                take(path.relative_to(source).as_posix(), path.stat().st_size, lambda p=path: p.open("rb"))
    else:
        prefix = _read_prefix(source)
        if prefix[:4] == b"TPZL":
            kind = "tpzl"
            image = Ext2Image(decode_tpzl(source.read_bytes(), progress))
            scan_ext2(image)
        elif (
            (len(prefix) >= 0x43A and prefix[0x438:0x43A] == b"\x53\xef")
            or _looks_like_ext2_superblock(prefix)
        ):
            kind = "ext2"
            image = Ext2Image(source.read_bytes())
            scan_ext2(image)
        elif zipfile.is_zipfile(source):
            kind = "zip"
            try:
                with zipfile.ZipFile(source) as z:
                    for entry in z.infolist():
                        entry_kind = stat.S_IFMT(entry.external_attr >> 16)
                        if not entry.is_dir() and entry_kind in (0, stat.S_IFREG):
                            take(entry.filename, entry.file_size, lambda e=entry: z.open(e))
            except zipfile.BadZipFile as exc:
                raise ValueError("Damaged ZIP archive / ZIP 压缩包损坏") from exc
        else:
            kind = "tar"
            try:
                with tarfile.open(source, "r|*") as t:
                    for entry in t:
                        if entry.isfile():
                            take(entry.name, entry.size, lambda e=entry: t.extractfile(e))
            except tarfile.TarError as exc:
                raise ValueError(SUPPORTED + " (ext2 superblock magic 0xef53 missing) / 未识别输入格式") from exc

    destination.mkdir(parents=True, exist_ok=True)
    out = Path(tempfile.mkdtemp(prefix="rx1-", dir=destination))
    report = {}
    for name in NAMES:
        if name in data:
            (out / name).write_bytes(data[name])
            report[name] = {
                "status": "ok",
                "bytes": len(data[name]),
                "input": kind,
                "source": origins[name],
                "purpose": PURPOSE[name],
            }
        else:
            status = problems.get(name, "missing / 缺失")
            item = {"status": status, "input": kind, "purpose": PURPOSE[name]}
            if status.startswith("duplicate"):
                item["sources"] = sources.get(name, [])
                item["detail"] = "conflicting copies in input / 输入中存在多份同名文件"
            elif name in origins:
                item["source"] = origins[name]
                if name in details:
                    item["detail"] = details[name]
            else:
                item["detail"] = "not found in input / 输入中未找到"
            report[name] = item
    (out / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return out, report


def main(arg):
    print("RX1 Unpack", VERSION)
    if not arg:
        print("Drop a folder, ZIP/TAR archive, TPZL partition backup or ext2 image onto Unpack.cmd.")
        print("或将目录、ZIP/TAR 压缩包、TPZL 应用分区备份或 ext2 镜像拖到 Unpack.cmd。")
        arg = input("Path / 路径: ").strip().strip('"')
    if not arg:
        return 1
    source = Path(arg).resolve(strict=True)
    out, report = collect(source, ROOT / "research-output")
    kind = next(iter(report.values()))["input"]
    print(f"Input / 输入格式: {kind}")
    for name, item in report.items():
        print(name, item["status"])
    count = sum(item["status"] == "ok" for item in report.values())
    print(f"{count}/{len(NAMES)}  {out}")
    if not count:
        print("No research files found / 未找到研究文件，请检查输入内容")
    return 0 if count == len(NAMES) else 2


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else ""))
    except FileNotFoundError as error:
        print("Input not found / 找不到输入文件:", error.filename or error, file=sys.stderr)
        sys.exit(1)
    except (OSError, ValueError, EOFError, RuntimeError, zipfile.BadZipFile) as error:
        print("Cannot extract / 提取失败:", error, file=sys.stderr)
        sys.exit(1)
