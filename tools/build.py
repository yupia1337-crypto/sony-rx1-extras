"""Windows x64 build. Run from Build.cmd. No USB session and no firmware input."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from guide import build_guides
BUILD = ROOT / "build"
CACHE = BUILD / "cache"
DIST = ROOT / "dist"
WIN = Path(os.environ["SystemRoot"])
VERSION = (ROOT / "VERSION").read_text(encoding="ascii").strip()
CURL = [str(WIN / "System32/curl.exe"), "-fsSL", "--proto", "=https",
        "--proto-redir", "=https", "--retry", "2", "--connect-timeout", "20",
        "--max-time", "240"]
UPSTREAM = "sony-rx1-ram-unlock"
PMCA = "Sony-PMCA-RE"
SOURCES = [
    ("huchenz1", UPSTREAM, "main", ["LICENSE", "rx1_ram_unlock.py"]),
    ("ma1co", PMCA, "master", [
        "LICENSE.txt", "pmca/__init__.py", "pmca/util/__init__.py",
        "pmca/usb/__init__.py", "pmca/usb/constants.py", "pmca/usb/crypto.py",
        "pmca/usb/sony.py", "pmca/usb/driver/__init__.py",
        "pmca/usb/driver/generic/__init__.py", "pmca/usb/driver/generic/libusb.py"]),
]
WHEELS = [
    ("pyusb", "1.3.1", "py3-none-any", "usb"),
    ("pycryptodomex", "3.24.2", "cp37-abi3-win_amd64", "Cryptodome"),
]


def step(message):
    print(message, flush=True)


def fetch(name, get_url):
    path = CACHE / name
    if not path.exists():
        step("  Downloading " + name)
        tmp = path.with_suffix(path.suffix + ".part")
        subprocess.run([*CURL, "-o", str(tmp), get_url()], check=True)
        with ZipFile(tmp):
            pass
        tmp.replace(path)
    return path


def wheel_url(name, version, filename):
    metadata = subprocess.check_output([*CURL, f"https://pypi.org/pypi/{name}/{version}/json"])
    for entry in json.loads(metadata)["urls"]:
        if entry["filename"] == filename and entry["url"].startswith("https://files.pythonhosted.org/"):
            return entry["url"]
    raise RuntimeError("No matching Windows wheel for " + filename)


def extract(archive, member, folder, relative):
    dest = (folder / relative).resolve()
    if not dest.is_relative_to(folder.resolve()) or ":" in relative or "\\" in relative:
        raise ValueError("Unexpected archive member")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with archive.open(member) as src, dest.open("xb") as target:
        shutil.copyfileobj(src, target)


def dependencies(app):
    for owner, repo, branch, files in SOURCES:
        url = f"https://codeload.github.com/{owner}/{repo}/zip/refs/heads/{branch}"
        with ZipFile(fetch(f"{repo}-{branch}.zip", lambda: url)) as z:
            for name in files:
                extract(z, f"{repo}-{branch}/{name}", app / "deps" / repo, name)
    for name, version, tag, package in WHEELS:
        filename = f"{name}-{version}-{tag}.whl"
        with ZipFile(fetch(filename, lambda: wheel_url(name, version, filename))) as z:
            for member in z.namelist():
                if member.endswith("/") or "/SelfTest/" in member:
                    continue
                if member.startswith(package + "/") or (
                    ".dist-info/" in member and "LICENSE" in member.upper()
                ):
                    extract(z, member, app / "runtime", member)


def stage(app):
    runtime = app / "runtime"
    runtime.mkdir(parents=True)
    with ZipFile(CACHE / "python-3.13.12-embed-amd64.zip") as z:
        for member in z.namelist():
            if not member.endswith("/"):
                extract(z, member, runtime, member)
    (runtime / "python313._pth").write_text("python313.zip\n.\n..\n", encoding="ascii")
    dependencies(app)
    for f in ["VERSION", "LICENSE", "rx1.py", "README.md", "README.en.md", "CONTRIBUTING.md", "Unpack.cmd",
              "tools/backup_rx1.py", "tools/rx1_image.py", "tools/unpack.py", "tools/archive_ui.py",
              "tools/test_backup_rx1.py", "tools/test_unpack.py", "tools/test_archive_ui.py",
              "docs/field-notes.md", "docs/field-notes.en.md", "docs/build.md", "docs/build.en.md",
              "docs/use.md", "docs/use.en.md",
              "android/README.md", "color/README.md", "color/pasm_profile.py", "color/test_profiles.py",
              "color/YUPIA-Club-RX1-0.03.00.cube", "color/club-flash-0.01.00.json",
              "color/real-red-0.01.00.json", "color/yangtao-deep-0.02.00.json",
              "color/yangtao-pasm-0.04.00.json", "color/yangtao-scn-0.03.00.json"]:
        (app / f).parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(ROOT / f, app / f)
    research = app / "docs/research"
    research.mkdir()
    for name in ("README", "experiments", "mapping", "questions", "unpack"):
        for ext in (".md", ".en.md"):
            shutil.copyfile(ROOT / "docs/research" / (name + ext), research / (name + ext))
    (app / "wheel").mkdir()
    for f in ["__init__", "demo", "iso_step", "rx1_all_modes", "rx1_wheel",
              "test_all_modes", "test_desktop", "test_iso_step", "test_public", "test_wheel"]:
        shutil.copyfile(ROOT / "wheel" / (f + ".py"), app / "wheel" / (f + ".py"))
    for script in ("launch.py", "desktop.py"):
        shutil.copyfile(ROOT / "tools" / script, app / script)


def run(app, args):
    subprocess.run(args, cwd=app, check=True)


def verify(app):
    python = app / "runtime/python.exe"
    for suite in ["wheel", "color", "tools"]:
        run(app, [python, "-B", "-X", "utf8", "-m", "unittest", "discover", "-s", suite])
    for script in (app / "tools").glob("test_*.py"):
        script.unlink()
    exe = app / "RX1-cli.exe"
    run(app, [exe, "check"])
    demo = subprocess.check_output([exe, "demo"], cwd=app, encoding="utf-8")
    print(demo, end="")
    states = [s for s in demo.splitlines() if s in ("Original", "Active", "Incomplete")]
    if states != ["Original", "Active", "Original"] or not all(
        line in demo.splitlines() for line in ("400 -> 500", "500 -> 640", "AUTO -> AUTO")
    ):
        raise RuntimeError("Unexpected wheel demo output")
    run(app, [python, "-B", "-c",
              "import rx1; from color import pasm_profile as p; _,_,u=rx1.dependencies(); "
              "print(p.make_spec(u.COLOR_SLOTS['portrait'],u.ColorPresetSpec).key)"])


def publish(app, work):
    DIST.mkdir(exist_ok=True)
    name = f"sony-rx1-extras-{VERSION}-win-x64.zip"
    archive = work / name
    with ZipFile(archive, "x", ZIP_DEFLATED, compresslevel=5) as z:
        for path in sorted(app.rglob("*")):
            if path.is_file():
                z.write(path, path.relative_to(work))
    target = DIST / "RX1"
    previous = None
    if target.exists():
        if target.is_symlink() or target.resolve() != target.absolute() or not (target / "RX1.exe").is_file():
            raise RuntimeError("Move the existing dist/RX1 folder aside before building.")
        previous = Path(tempfile.mkdtemp(prefix="previous-", dir=BUILD)) / "RX1"
        target.rename(previous)
        step("Previous build: " + str(previous))
    try:
        app.rename(target)
        archive.replace(DIST / name)
    except OSError:
        if target.exists() and not app.exists():
            target.rename(app)
        if previous is not None:
            previous.rename(target)
        raise
    step("Ready / 构建成功  dist\\RX1\\RX1.exe")
    step("ZIP  dist\\" + name)


def main():
    if not re.fullmatch(r"\d+\.\d{2}\.\d{2}", VERSION):
        raise ValueError("Expected x.xx.xx in VERSION")
    if sys.version_info[:3] != (3, 13, 12) or sys.maxsize <= 2**32:
        raise SystemExit("Use Build.cmd on Windows x64")
    with tempfile.TemporaryDirectory(prefix="stage-", dir=BUILD) as tmp:
        work = Path(tmp)
        app = work / "RX1"
        step("[2/5] Preparing dependencies / 准备依赖")
        stage(app)
        step("[3/5] Compiling RX1.exe / 编译启动器")
        compiler = WIN / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
        wpf = compiler.parent / "WPF"
        common = [compiler, "/nologo", "/codepage:65001", "/platform:x64", "/optimize+"]
        ui = [*common, "/r:System.Xaml.dll", "/r:System.Windows.Forms.dll", "/r:System.Web.Extensions.dll", *[f"/r:{wpf / (x + '.dll')}" for x in
              ("WindowsBase", "PresentationCore", "PresentationFramework")],
              f"/resource:{ROOT / 'tools/Main.xaml'},Main.xaml"]
        run(app, [*common, "/out:RX1-cli.exe", ROOT / "tools/Launcher.cs"])
        run(app, [*ui, "/target:winexe", "/main:Gui", "/out:RX1.exe",
                  ROOT / "tools/Launcher.cs", ROOT / "tools/Gui.cs", ROOT / "tools/Window.cs", ROOT / "tools/Archive.cs"])
        run(app, [*ui, "/out:Review.exe", ROOT / "tools/Review.cs", ROOT / "tools/Window.cs", ROOT / "tools/Archive.cs"])
        from unpack import PURPOSE
        screens = BUILD / "screens"
        screens.mkdir(exist_ok=True)
        preview = dict(stage="result", size=95*1024*1024, kind="tpzl", rows=[
            dict(name=k, status="missing" if k=="key_config.bin" else "ok", **v)
            for k, v in PURPOSE.items()])
        (screens / "review.json").write_text(json.dumps(preview), encoding="utf8")
        run(app, [app / "Review.exe", screens])
        (app / "Review.exe").unlink()
        (app / "docs/images").mkdir()
        for language in ("zh", "en"):
            for state in ("absent", "original", "active", "backup", "result"):
                name = f"{language}-{state}.png"
                shutil.copyfile(BUILD / "screens" / name, app / "docs/images" / name)
        build_guides(app)
        step("[4/5] Offline tests and portable app checks / 离线测试与成品检查")
        verify(app)
        step("[5/5] Packaging / 打包")
        publish(app, work)


if __name__ == "__main__":
    main()
