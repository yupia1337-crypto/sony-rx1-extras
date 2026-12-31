# Develop RX1 Extras

[中文](build.md) · [Camera user guide](use.en.md) · [Download source ZIP](https://github.com/yupia1337-crypto/sony-rx1-extras/archive/refs/heads/main.zip)

[Application backup and extraction](research/unpack.en.md) · [Camera verification](field-notes.en.md)

## Run it first

1. On Windows 10/11 x64, extract the source ZIP to a local folder such as `C:\RX1`. Open the folder containing `Build.cmd` in [VS Code](https://code.visualstudio.com/).
2. Double-click **Build.cmd**. The first build downloads Python and dependencies, compiles the window, checks both languages and tests the wheel, color, backup and extraction modules. Leave the camera disconnected.
3. Open **dist\RX1\RX1.exe** and choose **Offline demo → Simulate one click**. Check that ISO 400 becomes 500. Switch languages at the top right.
4. Choose Terminal → New Terminal in VS Code. From the source root run these commands in PowerShell. Edit source files and rebuild to refresh the generated app in `dist`.

```powershell
.\Build.cmd --ci
.\dist\RX1\RX1-cli.exe demo
```

Look for `Original → Active → Original`. The window illustrates ISO steps. The command-line demo also applies, verifies and undoes the mapping on an in-memory camera.

## Pick a starting point

| Task | Open | Check |
| --- | --- | --- |
| Window layout or camera drawing | `tools/Main.xaml` | Inspect `build/screens/en-absent.png` after rebuilding |
| Bilingual screens and confirmation dialogs | `tools/Window.cs` · `tools/Archive.cs` · `tools/Main.xaml` | `tools/Review.cs` · 25 wheel states, 8 archive states and 7 dialogs |
| USB detection and messages | `environment` and `classify` in `tools/desktop.py` | `wheel/test_desktop.py` |
| ISO steps and limits | `target_iso` in `wheel/iso_step.py` | `wheel/test_iso_step.py` |
| Live wheel mapping and AUTO guard | `ORDER` and `run` in `wheel/rx1_all_modes.py` | Start with `test_order` in `wheel/test_all_modes.py` |
| Interrupted changes and battery swaps | `checkpoint`, `restore`, `archive_reset` | `test_disconnect_and_second_interruption`, `test_reapply_after_camera_reset` |
| Research file extraction or application partition reading | `collect`, `NAMES` and `PURPOSE` in `tools/unpack.py` · `tools/rx1_image.py` | `python -B tools/test_unpack.py` |
| Android app or color profiles | [Android Studio project](../android/) · [Color and LUTs](../color/) | Optional builds and color tests below |

## First change: rename a button

Find `B("Demo").Content` in `tools/Window.cs`. Change `Offline demo` to `Try the wheel` and the corresponding Chinese text from 离线演示 to 试转背盘. Save, run `.\Build.cmd --ci` and look at `build/screens/en-absent.png` and `zh-absent.png`. Open the new RX1.exe and switch languages to see the button change. This exercise takes you through a complete edit and rebuild without touching a camera.

## What happens when you enable the wheel?

```mermaid
flowchart TD
  A["Main.xaml and Window.cs · Detect and confirm"] --> B["desktop.py · Checks, journal and status codes"]
  B --> C["rx1.py · Model check and connection"]
  C --> D["rx1_all_modes.py · Check, apply, read back"]
  D --> E["Return to the window after USB recovery"]
  C --> F["Upstream RX1 project and Sony-PMCA-RE"]
  D --> G["pending.json · Recovery record"]
```

Startup checks the local environment. Detect camera calls `rx1.execute` through `desktop.py`. After confirmation, `apply` enters the historical `test` branch in the core. **That branch writes to camera RAM on real hardware.** The offline suite passes a simulated `Table`. The numerical reference models ISO steps separately. The camera uses its native stepping list. Both detection and activation recheck the body. Restore removes the wheel binding before restoring ISO order.

[The upstream project](https://github.com/huchenz1/sony-rx1-ram-unlock) provides model checks and address translation. [Sony-PMCA-RE](https://github.com/ma1co/Sony-PMCA-RE) provides USB transport. Start in this project's `wheel` folder for behavior changes and `tools/build.py` for packaging.

## Second exercise: test fixed ISO and AUTO

Find 400 in `FIXED_ISOS` in `wheel/iso_step.py`. Its next neighbor is 500. Run the numerical model directly from source.

```powershell
$py = '.\build\python-3.13.12\python.exe'
& $py -B -c "import sys; sys.path.insert(0,'wheel'); from iso_step import target_iso,FIXED_ISOS; print(target_iso(400,FIXED_ISOS,1))"
```

Expect `500`. Change the final step count from `1` to `2` and expect `640`. Replace `400` with `'AUTO'` and expect `AUTO`. This numerical model illustrates the rule. The live loader uses the native menu order in `rx1_all_modes.py`.

After editing the source, run the relevant tests in the same PowerShell window and rebuild the portable app.

```powershell
& $py -B -X utf8 -m unittest discover -s wheel -v
& $py -B -X utf8 -m unittest discover -s color -v
.\Build.cmd --ci
```

Use `RX1-cli.exe check` and `RX1-cli.exe demo` for command-line checks. CLI actions `status`, `apply` and `restore` operate on the camera immediately. Use the graphical RX1.exe for confirmation prompts.

## From the backup button to the file list

In **Backup & Extract**, choose **Back up & extract** for a camera or **Open image** or **Open folder** for local inputs. Choose **Show results** for the current run.

1. Start at `RunArchive` in `tools/Archive.cs`. It runs the portable `desktop.py` and reads one JSON event per line. `read` reports received bytes and `decode` counts processed entries.
2. `tools/archive_ui.py` handles `backup` and `extract`. Extraction reads local files directly. In `tools/backup_rx1.py`, `backup_session` checks the model and firmware separately and `backup` starts extraction after ending the camera session.
3. Run `.\Build.cmd --ci` and inspect both languages under `build/screens`. The portable build runs 62 offline tests including 26 for backup and extraction. Update `tools/test_archive_ui.py` and the `Job` type in `tools/Archive.cs` together when changing events.

The backup script read 95 MiB from an original RX1 with product code `0080812147` and firmware 1.00. The 1.01.00 desktop workflow reopened that image offline and extracted all 16 libraries. The partition lacked `key_config.bin`.

## Offline unpacking and file extraction

`Unpack.cmd` calls `tools/unpack.py`, which detects folders, ZIP/TAR archives, TPZL application partition backups and ext2 images by content. TPZL decoding and read-only ext2 scanning live in `tools/rx1_image.py`, use only the Python standard library and run from a source ZIP without `deps/`. Extraction rules are in `NAMES`, `PURPOSE` and `collect` in `tools/unpack.py`; results and the manifest go to `research-output/rx1-…/`.

```powershell
python -B -X utf8 tools\unpack.py "D:\RX1\nflasha8"
python -B tools\test_unpack.py
```

To add a research file, register it in `NAMES` and `PURPOSE`, then add a synthetic fixture in `tools/test_unpack.py`. When changing TPZL or ext2 reading, cover normal extraction, missing files, duplicate names, damaged inputs and a standalone run from a fresh source folder. See the [unpack guide](research/unpack.en.md) for input formats, report fields and next research leads; attribution and license notes are in the `tools/rx1_image.py` header.

## Battery-swap research

Run the three commands in the [research handbook](https://github.com/yupia1337-crypto/sony-rx1-extras/blob/main/docs/research/README.en.md) to check both AUTO modes and all four fixed endpoints. The [four control cases](https://github.com/yupia1337-crypto/sony-rx1-extras/blob/main/docs/research/experiments.en.md#e2) show why restoring the wheel assignment alone can move AUTO to 50.

Read the [field notes](field-notes.en.md) and [Issue #1](https://github.com/yupia1337-crypto/sony-rx1-extras/issues/1). A simulated reapply after reset already works. The goal is two battery swaps with fixed ISO and AUTO protection intact, no external reload, and normal shutter, playback and color behavior. Native menu observations, offline reproductions and rollback tests are welcome.

## Build environment

- The build uses Windows curl, tar and the .NET Framework 4.8 C# compiler. It downloads [embedded Python 3.13.12 x64](https://www.python.org/downloads/release/python-31312/), [PyUSB 1.3.1](https://pypi.org/project/pyusb/1.3.1/) and [PyCryptodomeX 3.24.2](https://pypi.org/project/pycryptodomex/3.24.2/).
- The first build fetches [sony-rx1-ram-unlock on main](https://github.com/huchenz1/sony-rx1-ram-unlock) and [Sony-PMCA-RE on master](https://github.com/ma1co/Sony-PMCA-RE). These branches change over time. Keep `build\cache` to reuse the same downloads offline. Rename it to retain your previous inputs before refreshing.
- Each build compiles in a staging directory, checks the wheel and color modules, and simulates applying and restoring the mapping. After success it updates `dist\RX1`. Previous folders go to `build\previous-*`. Make changes in the source tree.
- For a separate Python development environment, install Git and Python 3.10+, run `.\setup.ps1` and check imports with `.\.venv\Scripts\python.exe rx1.py check`. This environment uses its own dependencies.

## Optional Android and ARM builds

The Windows app builds on its own. For Android and native development, prepare these additional tools.

1. Install JDK 17 and confirm that `javac -version` works. In Android Studio, choose **Tools → SDK Manager**. Install SDK Platform 34, Build-Tools 34.0.0, Command-line Tools (latest) and [NDK (Side by side)](https://developer.android.com/studio/projects/install-ndk). We tested the ARM build with NDK r27d.
2. Set `ANDROID_HOME` to the SDK path shown there. If `%USERPROFILE%\.android\debug.keystore` is missing, open `android` in Android Studio and build a debug APK once to create the local debug key.
3. Run the following from the source root, adjusting the SDK path if needed. For a standalone NDK, set `RX1_LLVM_BIN` to the folder containing `clang.exe`.

```powershell
$env:ANDROID_HOME = "$env:LOCALAPPDATA\Android\Sdk"
.\Build.cmd --all
```

| Output | Individual command | Location |
| --- | --- | --- |
| Windows wheel app | `.\Build.cmd --ci` | `dist\RX1\RX1.exe` and the portable ZIP |
| Android property reader | `.\tools\build-extras.ps1 -Target android` | `dist\android\RX1-Photo-Info-0.04.04.apk` |
| ARM prototypes | `.\tools\build-extras.ps1 -Target arm` | Three object files under `dist\arm\` |

The Android app reads camera properties. The ARM objects support offline development. Use the Windows app to adjust the wheel.

## Troubleshooting

| Symptom | Next step |
| --- | --- |
| Download timeout | Check access to python.org, pypi.org, files.pythonhosted.org and codeload.github.com, then retry |
| Archive read error | Move the affected file out of `build\cache` and rebuild to download a fresh copy |
| Access denied when replacing the app | Close the old app and any program holding its files open. Build in a writable local folder. |
| USB library missing | Check the [libusb Windows guide](https://github.com/libusb/libusb/wiki/Windows) and [upstream setup](https://github.com/huchenz1/sony-rx1-ram-unlock). Prepare the 64-bit runtime and camera driver, then check again. |
| Interrupted transfer | Keep `%LOCALAPPDATA%\sony-rx1-extras\pending.json` and follow [recovery](field-notes.en.md). |
