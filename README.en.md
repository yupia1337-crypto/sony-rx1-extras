# Sony RX1 Extras · Rear-wheel ISO

[中文](README.md) · [Help wanted: battery swaps](https://github.com/yupia1337-crypto/sony-rx1-extras/issues/1) · [MIT](LICENSE)

Turn the rear DISP wheel in still view to step through fixed ISO values. AUTO should stay on AUTO. The top dial keeps its native role.

This independent companion to [huchenz1/sony-rx1-ram-unlock](https://github.com/huchenz1/sony-rx1-ram-unlock) uses upstream model checks and address translation and [ma1co/Sony-PMCA-RE](https://github.com/ma1co/Sony-PMCA-RE) for communication. The wheel mapping, AUTO guard, recovery logic and tests live here. No other unlocks are required.

**Target:** Windows, original DSC-RX1, firmware 1.00, product code `0080812110` only. The original 0.05.00 prototype was tried on one body. The public 0.05.01 integration has simulator coverage and awaits hardware confirmation. Changes are volatile. Removing the battery clears the feature.

## Try it offline

Run `python -B wheel/demo.py` from the project root with Python 3.10+. No USB connection is opened.

## Use the wheel

1. Use a local NTFS folder, Git, Python 3.10+ and a working libusb environment compatible with the [upstream project](https://github.com/huchenz1/sony-rx1-ram-unlock). Run `powershell -NoProfile -File .\setup.ps1`. Setup downloads both dependencies into `deps/` and installs Python packages in `.venv/`. It leaves drivers untouched.
2. Use a charged battery and a reliable cable. Close other camera software. Connect one camera in Mass Storage mode. Avoid simultaneous modifications. Even status switches USB modes.
3. Run `.\.venv\Scripts\python.exe rx1.py status`. For `Original` only, run `.\.venv\Scripts\python.exe rx1.py apply`. Skip loading if already `Active`. For `Incomplete`, restore first. Stop if the model or layout check fails.
4. Wait for `Active` and `Camera returned to USB mass storage.` Wait for the access lamp to turn off, safely eject, then disconnect. In A mode set ISO 400, leave the menu, move one detent and back. Test both directions in AUTO and check the top dial in M.
5. To undo, reconnect the same body on the same Windows account and run `.\.venv\Scripts\python.exe rx1.py restore`. Keep `%LOCALAPPDATA%\sony-rx1-extras\pending.json` private. Preserve it after interruptions. Check status before retrying. Never invent a replacement journal or force a mismatching layout.

The loader changes only the wheel and ISO menu in RAM. It leaves the last ISO setting and color profiles alone. An ordinary restart once retained the mapping, but retention is unreliable. [Issue #1](https://github.com/yupia1337-crypto/sony-rx1-extras/issues/1) tracks persistence, including **both** wheel mapping and AUTO protection.

[Tests and contributions](CONTRIBUTING.md) · [Read-only Android app](android/) · [Color experiments](color/)
