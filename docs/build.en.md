# Build Sony RX1 Extras from source

[中文](build.md) · [Wheel guide](../README.en.md) · [Field notes and recovery](field-notes.en.md)

## First build

1. Use a Windows 10 22H2 or Windows 11 x64 PC. [Download the source ZIP](https://github.com/yupia1337-crypto/sony-rx1-extras/archive/refs/heads/main.zip) and choose **Extract All**. A short folder such as `C:\RX1` works well.
2. Open the folder containing `README.md` and **double-click Build.cmd**. The first build downloads dependencies. Leave the camera disconnected.
3. When you see **Ready**, open `dist\RX1\RX1.exe`. Enter **1** to try the simulator.
4. To move the app to another PC, copy the **win-x64.zip** in `dist` and extract the whole archive. Keep the EXE beside its runtime and data folders.

## Start with the simulator

The simulator prints `Original → Active → Original` as it applies and undoes the mapping. It then shows `400 → 500`, `500 → 640` and `AUTO → AUTO`. These are simulated values.

Choose one action each time you open the EXE.

| Key | Action | Expected result |
| --- | --- | --- |
| 1 | Offline demo | Watch the ISO steps above |
| 2 | Check installation | See whether libusb is available |
| 3 | Camera status | Apply only at `Original`. At `Active`, try the wheel. At `Incomplete`, restore first. |
| 4 | Apply | Wait for `Active` and the USB return message |
| 5 | Restore | Use the same body, computer and Windows account. Check with 3 again. |

Actions 3–5 require you to type `YES`. Use the original DSC-RX1 with firmware 1.00 and product code `0080812110`. Charge the battery, select Mass Storage mode and connect just one camera with a data cable. Wait for `Camera returned to USB mass storage.` and for the access lamp to go out before safely ejecting.

In A mode, select ISO 400 and close the menu. Turn the rear DISP wheel one click each way. ISO should change and return to 400. Repeat with AUTO and check that AUTO stays selected. Use 3 to check again after a battery swap.

## Where to start in the code

Open the **source folder** in [VS Code](https://code.visualstudio.com/). Choose Terminal → New Terminal and select PowerShell. Run `Build.cmd` once to prepare the Python interpreter used below.

| Goal | Start here | Next |
| --- | --- | --- |
| Understand ISO steps | `target_iso` in `wheel/iso_step.py` | Fixed, AUTO and boundary cases in `wheel/test_iso_step.py` |
| Work on the wheel and AUTO guard | `test_order` in `wheel/test_all_modes.py` | `ORDER` and `run` in `wheel/rx1_all_modes.py` |
| Research battery swaps | [Field notes](field-notes.en.md) and [Issue #1](https://github.com/yupia1337-crypto/sony-rx1-extras/issues/1) | `test_reapply_after_camera_reset` models reloading after a reset |
| Change the menu or build | `tools/Launcher.cs` and `tools/launch.py` | `Build.cmd` and `tools/build.py` |
| Work on color | [Profile guide](../color/README.md#english) and `color/pasm_profile.py` | `color/test_profiles.py` |
| Work on Android OTG | Open `android` in [Android Studio](https://developer.android.com/studio) | `MainActivity.java` for the UI and `StandardPhotoCheck.java` for camera properties |

### First exercise: one click from ISO 400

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

`--ci` runs the same build without pausing at the end. Use `RX1.exe check` and `RX1.exe demo` for automated checks. Command-line `status`, `apply` and `restore` execute immediately. The interactive menu asks for confirmation first.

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
| Option 2 cannot find libusb | Check the [libusb Windows guide](https://github.com/libusb/libusb/wiki/Windows) and [upstream setup](https://github.com/huchenz1/sony-rx1-ram-unlock). Prepare the 64-bit runtime and camera driver, then check again. |
| Incomplete or interrupted transfer | Keep `%LOCALAPPDATA%\sony-rx1-extras\pending.json` and follow [recovery](field-notes.en.md). |
