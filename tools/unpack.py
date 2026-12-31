"""Collect research files from an RX1 filesystem directory, ZIP or TAR."""
from pathlib import Path
import json
import sys
import tarfile
import tempfile
import zipfile
import stat

ROOT = Path(__file__).resolve().parents[1]
VERSION = "0.01.00"
NAMES = (
    "libObj.so", "key_config.bin", "libMWF.so", "libSysDef.so",
    "libBizFw.so", "libInfraCameraProfile.so", "libbackup.so",
    "libosal_uipc.so", "libosal_utm.so", "dataflowInfraFramework.so",
    *(f"viewUnified{i}.so" for i in range(2, 9)),
)
LIMIT = 64 * 1024 * 1024


def collect(source, destination):
    """Read only named regular files. Never use archive paths as output paths."""
    data = {}
    problems = {}

    def take(path, size, opener):
        name = str(path).replace("\\", "/").split("/")[-1]
        if name not in NAMES:
            return
        if name in data or name in problems:
            data.pop(name, None)
            problems[name] = "duplicate / 同名冲突"
            return
        if not 0 < size <= LIMIT or size + sum(map(len, data.values())) > LIMIT:
            problems[name] = "invalid size / 大小异常"
            return
        with opener() as stream:
            content = stream.read(size + 1)
        if len(content) != size:
            raise ValueError("Incomplete file / 文件不完整")
        if name.endswith(".so") and (
            len(content) < 52 or content[:6] != b"\x7fELF\x01\x01"
            or content[16:20] != b"\x03\x00\x28\x00"
        ):
            problems[name] = "expected ARM ELF32 / 库格式不符"
            return
        data[name] = content

    if source.is_dir():
        for p in source.rglob("*"):
            if p.name in NAMES and not p.is_symlink() and p.is_file():
                take(p, p.stat().st_size, lambda: p.open("rb"))
    elif zipfile.is_zipfile(source):
        with zipfile.ZipFile(source) as z:
            for entry in z.infolist():
                kind = stat.S_IFMT(entry.external_attr >> 16)
                if not entry.is_dir() and kind in (0, stat.S_IFREG):
                    take(entry.filename, entry.file_size, lambda: z.open(entry))
    else:
        try:
            with tarfile.open(source, "r|*") as t:
                for entry in t:
                    if entry.isfile():
                        take(entry.name, entry.size, lambda: t.extractfile(entry))
        except tarfile.TarError as exc:
            raise ValueError("Expected a directory, ZIP or TAR / 请选择目录、ZIP 或 TAR") from exc

    destination.mkdir(parents=True, exist_ok=True)
    out = Path(tempfile.mkdtemp(prefix="rx1-", dir=destination))
    report = {}
    for name in NAMES:
        if name in data:
            (out / name).write_bytes(data[name])
            report[name] = {"status": "ok", "bytes": len(data[name])}
        else:
            report[name] = {"status": problems.get(name, "missing / 缺失")}
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2),
                                     encoding="utf-8")
    return out, report


def main(arg):
    print("RX1 Unpack", VERSION)
    if not arg:
        print("Enter path to folder or archive / 请粘贴目录或压缩包路径")
        arg = input().strip().strip('"')
    if not arg:
        return 1
    out, report = collect(Path(arg).resolve(strict=True), ROOT / "research-output")
    for name, item in report.items():
        print(name, item["status"])
    count = sum(item["status"] == "ok" for item in report.values())
    print(f"{count}/{len(NAMES)}  {out}")
    if not count:
        print("No research files found / 未找到研究文件，请检查输入包内容")
    return 0 if count == len(NAMES) else 2


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else ""))
    except (OSError, ValueError, EOFError, RuntimeError, zipfile.BadZipFile) as error:
        print("Cannot extract / 提取失败", error, file=sys.stderr)
        sys.exit(1)
