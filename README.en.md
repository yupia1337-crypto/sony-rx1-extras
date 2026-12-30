# Sony RX1 Extras · Rear-wheel ISO

[中文](README.md) · [Field notes and recovery](docs/field-notes.en.md) · [Help wanted: battery swaps](https://github.com/yupia1337-crypto/sony-rx1-extras/issues/1) · [MIT](LICENSE)

**Change ISO without opening a menu.** In still view, turn the rear DISP wheel to step through fixed ISO values. If you select AUTO, turning the wheel should leave it there. In manual mode the top dial still controls shutter speed.

[Download the source ZIP](https://github.com/yupia1337-crypto/sony-rx1-extras/archive/refs/heads/main.zip) · [Run the offline demo](#try-it-offline) · [Check camera compatibility](#check-the-camera)

This independent companion to [huchenz1/sony-rx1-ram-unlock](https://github.com/huchenz1/sony-rx1-ram-unlock) uses upstream model checks and address translation and [ma1co/Sony-PMCA-RE](https://github.com/ma1co/Sony-PMCA-RE) for communication. The wheel mapping, AUTO guard, recovery logic and tests live here. No other unlocks are required.

**Target:** Windows, original DSC-RX1, firmware 1.00, product code `0080812110` only. The original 0.05.00 prototype was tried on one body. The public 0.05.01 integration has simulator coverage and awaits hardware confirmation. Changes are volatile. Removing the battery clears the feature.

## Try it offline

Run `python -B wheel/demo.py` from the project root with Python 3.10+. No USB connection is opened.

## Set up on Windows

Extract the ZIP to a local NTFS folder. Open PowerShell in the folder containing `rx1.py`. You'll need Git, Python 3.10 or later and a working libusb environment compatible with the [upstream project](https://github.com/huchenz1/sony-rx1-ram-unlock).

```powershell
powershell -NoProfile -File .\setup.ps1
```

Setup downloads both source dependencies into `deps/` and installs Python packages in `.venv/`. It leaves your drivers alone. A successful import check confirms the Python environment only.

## Check the camera

Use a charged battery and a reliable cable. Close other camera software and connect one camera in Mass Storage mode. Even a status check switches USB modes. Keep the cable connected until the camera returns to Mass Storage mode.

```powershell
.\.venv\Scripts\python.exe rx1.py status
```

| Status | What to do |
| --- | --- |
| `Original` | Run the apply command below once. |
| `Active` | Skip loading and try the wheel. |
| `Incomplete` | Keep the recovery record and [restore](#restore-the-original-wheel) first. |
| Model, firmware or layout check failed | Stop and save the error message privately. |

### Load the wheel mapping

Only run this command from `Original`. Close any other tools that change the wheel or ISO menu.

```powershell
.\.venv\Scripts\python.exe rx1.py apply
```

Wait for `Active` and `Camera returned to USB mass storage.` Once the access lamp goes out, safely eject and unplug the camera.

### Try it in still view

1. In A mode, use Fn to select ISO 400. Close the menu.
2. Turn the rear wheel one click, then one click back. ISO should change and return to 400.
3. Select AUTO, leave the menu and repeat. Check that AUTO is still selected.
4. Switch to M and check that the top dial still sets shutter speed. Stop and restore if the controls behave unexpectedly.

## Restore the original wheel

Reconnect the same camera using the same computer and Windows account.

```powershell
.\.venv\Scripts\python.exe rx1.py restore
```

Restore reverses the wheel mapping and ISO ordering. It leaves the current ISO and color settings alone. Keep `%LOCALAPPDATA%\sony-rx1-extras\pending.json` private. If a transfer stops or the record is missing, follow the [recovery instructions](docs/field-notes.en.md#recovering-after-an-interruption).

## Help keep the shortcut after a battery swap

One ordinary restart retained the shortcut, but removing the battery cleared it. We're looking for a way to keep **both the wheel assignment and AUTO protection** without reconnecting a phone or computer. If you've seen a related camera setting or can reproduce this behavior, please join [Issue #1](https://github.com/yupia1337-crypto/sony-rx1-extras/issues/1). Offline test cases are welcome too.

## Other tools

- [Android OTG property reader](android/README.md#english) checks which standard properties the camera reports.
- [Color experiments](color/README.md#english) include a desktop LUT, Yangtao profiles and a red-isolation trial.
- [Contributing](CONTRIBUTING.md) covers the tests and project structure.
