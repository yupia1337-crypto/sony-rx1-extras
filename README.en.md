# Sony RX1 Extras · Rear-wheel ISO

[中文](README.md) · [Field notes and recovery](docs/field-notes.en.md) · [Help wanted: battery swaps](https://github.com/yupia1337-crypto/sony-rx1-extras/issues/1) · [MIT](LICENSE)

**Change ISO without opening a menu.** In still view, turn the rear DISP wheel to step through fixed ISO values. If you select AUTO, turning the wheel should leave it there. In manual mode the top dial still controls shutter speed.

[Download the source ZIP](https://github.com/yupia1337-crypto/sony-rx1-extras/archive/refs/heads/main.zip) · [Build and developer guide](docs/build.en.md) · [Check camera compatibility](#check-the-camera)

This independent companion to [huchenz1/sony-rx1-ram-unlock](https://github.com/huchenz1/sony-rx1-ram-unlock) uses upstream model checks and address translation and [ma1co/Sony-PMCA-RE](https://github.com/ma1co/Sony-PMCA-RE) for communication. The wheel mapping, AUTO guard, recovery logic and tests live here. No other unlocks are required.

**Target:** Windows, original DSC-RX1, firmware 1.00, product code `0080812110` only. The original 0.05.00 prototype was tried on one body. The portable 0.06.00 build has simulator coverage and awaits hardware confirmation. Changes are volatile. Removing the battery clears the feature.

## Download the Windows app

**[Download the portable Windows x64 app · 0.06.00 (12.4 MiB)](https://github.com/yupia1337-crypto/sony-rx1-extras/releases/download/v0.06.00/sony-rx1-extras-0.06.00-win-x64.zip)** · [Latest release](https://github.com/yupia1337-crypto/sony-rx1-extras/releases/latest)

Choose **Extract All**, open `RX1\RX1.exe` and select **1** for the offline demo. Python is included. Keep the folder together. Before connecting a camera, select **2** to check libusb and follow the [camera guide](#check-the-camera).

## Build from source on Windows · 0.06.00

1. [Download the source ZIP](https://github.com/yupia1337-crypto/sony-rx1-extras/archive/refs/heads/main.zip) on Windows 10/11 x64. Choose **Extract All**.
2. Open the extracted folder and double-click **`Build.cmd`**. The first build downloads Python and the dependencies, runs tests and creates a portable app. You can build without a camera or firmware file.
3. When you see **Ready**, double-click **`dist\RX1\RX1.exe`** and enter **1**. The demo should show `400 → 500`, `500 → 640` and `AUTO → AUTO`.

To move the app to another PC, copy `dist\sony-rx1-extras-0.06.00-win-x64.zip` and extract it in full. To start developing, follow the [first ISO exercise and tools guide](docs/build.en.md).

## Check the camera

Open `RX1.exe` and choose **2** to check for libusb. See the [setup guide](docs/build.en.md) if it is missing. Each launch runs one action. Camera actions ask you to type `YES`.

Use a charged battery and a reliable cable. Close other camera software, connect one RX1 in Mass Storage mode and choose **3**. Even a status check switches USB modes.

| Status | What to do |
| --- | --- |
| `Original` | Open the app again and choose **4** to apply the mapping |
| `Active` | Skip loading and try the wheel |
| `Incomplete` | Keep the recovery record and [restore](#restore-the-original-wheel) first |
| Model, firmware or layout check failed | Stop and keep the error message private |

Wait for `Active` and `Camera returned to USB mass storage.` Once the access lamp goes out, safely eject and unplug the camera.

### Try it in still view

1. In A mode, use Fn to select ISO 400. Close the menu.
2. Turn the rear wheel one click, then one click back. ISO should change and return to 400.
3. Select AUTO, leave the menu and repeat. Check that AUTO is still selected.
4. Switch to M and check that the top dial still sets shutter speed. Stop and restore if the controls behave unexpectedly.

## Restore the original wheel

Reconnect the same camera using the same computer and Windows account. Choose **5** to restore, then **3** to confirm `Original`.

Restore reverses the wheel mapping and ISO ordering. It leaves the current ISO and color settings alone. Keep `%LOCALAPPDATA%\sony-rx1-extras\pending.json` private. If a transfer stops or the record is missing, follow the [recovery instructions](docs/field-notes.en.md#recovering-after-an-interruption).

## Help keep the shortcut after a battery swap

One ordinary restart retained the shortcut, but removing the battery cleared it. We're looking for a way to keep **both the wheel assignment and AUTO protection** without reconnecting a phone or computer. If you've seen a related camera setting or can reproduce this behavior, please join [Issue #1](https://github.com/yupia1337-crypto/sony-rx1-extras/issues/1). Offline test cases are welcome too.

## Other tools

- [Android OTG property reader](android/README.md#english) checks which standard properties the camera reports.
- [Color experiments](color/README.md#english) include a desktop LUT, Yangtao profiles and a red-isolation trial.
- [Contributing](CONTRIBUTING.md) covers the tests and project structure.
