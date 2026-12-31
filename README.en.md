# RX1 Extras · Rear-wheel ISO

[中文](README.md)  ·  **[Download the Windows portable app 1.00.00](https://github.com/yupia1337-crypto/sony-rx1-extras/releases/download/v1.00.00/sony-rx1-extras-1.00.00-win-x64.zip)**  ·  [All releases](https://github.com/yupia1337-crypto/sony-rx1-extras/releases)

[Extract 17 research files from a folder, ZIP/TAR, TPZL partition backup or ext2 image](https://github.com/yupia1337-crypto/sony-rx1-extras/blob/main/docs/research/unpack.en.md) · Source download includes `Unpack.cmd`

Turn the **rear DISP wheel** to change ISO while shooting. Each click moves about a third of a stop at fixed ISO. AUTO stays on AUTO. In M mode the top dial still sets shutter speed.

| What would you like to do? | Start here |
| --- | --- |
| Use the wheel on your camera | [Illustrated setup, shooting and recovery guide](docs/use.en.md) |
| Change the app | [Build from source, find the code and make your first change](docs/build.en.md) |
| Extract research files | [Unpack guide · drop your folder, archive, TPZL partition backup or ext2 image onto Unpack.cmd](https://github.com/yupia1337-crypto/sony-rx1-extras/blob/main/docs/research/unpack.en.md) |
| Continue reverse engineering | [Five-minute offline check](https://github.com/yupia1337-crypto/sony-rx1-extras/blob/main/docs/research/README.en.md) · [Function map](https://github.com/yupia1337-crypto/sony-rx1-extras/blob/main/docs/research/mapping.en.md) · [Experiments](https://github.com/yupia1337-crypto/sony-rx1-extras/blob/main/docs/research/experiments.en.md) |
| Keep the shortcut after a battery swap | [Field notes](docs/field-notes.en.md) · [Open questions and report template](https://github.com/yupia1337-crypto/sony-rx1-extras/blob/main/docs/research/questions.en.md) · [Join the discussion](https://github.com/yupia1337-crypto/sony-rx1-extras/issues/1) |

![The Windows app highlights the rear wheel in orange](docs/images/en-absent.png)

## First use

1. [Download the portable ZIP](https://github.com/yupia1337-crypto/sony-rx1-extras/releases/download/v1.00.00/sony-rx1-extras-1.00.00-win-x64.zip), choose **Extract All**, open the `RX1` folder and double-click **RX1.exe**. Try **Offline demo** first. Switch languages at the top right.
2. On the camera, select **MENU → Setup page 3 → USB Connection → Mass Storage**. Turn the camera on and connect it with a USB data cable. See [USB help](docs/use.en.md#usb) if prompted.
3. Click **Detect camera**. At **Original wheel · Ready**, choose **Enable wheel ISO** and confirm.
4. At **Rear-wheel ISO enabled**, wait for the access lamp to go out and safely eject. Select A and ISO 400, leave the menu and turn the wheel highlighted above.

For Windows 10/11 x64 and the original DSC-RX1, firmware 1.00, product code `0080812110`. Detection checks the model and firmware. The shortcut lives in RAM. Check again after a battery swap. To undo it, detect the same camera on the original Windows account and PC, then choose **Restore wheel**.

## Field results and credits

On one original RX1, the prototype adjusted fixed ISO in P/A/S/M, kept AUTO in A mode and preserved shutter control in M. Version 1.00.00 adds a bilingual desktop interface. It has passed offline and layout checks. [Hardware reports](https://github.com/yupia1337-crypto/sony-rx1-extras/issues) are welcome.

Maintained by [yupia1337-crypto](https://github.com/yupia1337-crypto). Thanks to [huchenz1/sony-rx1-ram-unlock](https://github.com/huchenz1/sony-rx1-ram-unlock) for model checks and address translation, and [ma1co/Sony-PMCA-RE](https://github.com/ma1co/Sony-PMCA-RE) for camera communication. This project provides the wheel mapping, AUTO guard, selective restore, desktop app and tests.

[Android OTG reader](android/) · [Desktop LUT and color experiments](color/) · [Contributing](CONTRIBUTING.md) · [MIT](LICENSE)
