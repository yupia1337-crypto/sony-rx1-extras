# Using RX1 Extras

[中文](use.md) · [Download the portable Windows app](https://github.com/yupia1337-crypto/sony-rx1-extras/releases/download/v1.01.00/sony-rx1-extras-1.01.00-win-x64.zip) · [Home](../README.en.md)

## 1　Open the app

Download the file ending in **win-x64.zip**. Choose **Extract All**, open the RX1 folder and double-click **RX1.exe**. Keep the other files in that folder. The language button at the top right remembers your choice. Open **Guide.en.html** in the same folder to read this illustrated guide offline.

**Choose a task.** Select Backup & Extract to back up or open files. For wheel control, choose **Offline demo** and click **Simulate one click**. The example changes from ISO 400 to 500, then 640. You can try this before connecting a camera.

![The orange ring marks the DISP wheel beside the screen](images/en-absent.png)

## 2　Connect the camera

Charge the original DSC-RX1 battery and use a Micro USB data cable that can transfer photos. Close photo import tools.

1. Disconnect the USB cable, press MENU and open page 3 of Setup, marked with a wrench.
2. Set **USB Connection → Mass Storage**. In Chinese, choose **海量存储器**. See [Sony's menu reference](https://helpguide.sony.net/gbmig/44695739/v1/cs/contents/06/04/11/11.html).
3. With the camera on, connect it directly to a USB port. Connect only one Sony camera. Follow the section for your task. Skip connection if you already have the files.

## 3　Backup & Extract

![Camera backup and local extraction buttons](images/en-backup.png)

### From the camera

1. Use an original DSC-RX1 with firmware 1.00 and product code `0080812110` or `0080812147`. Allow 336 MiB on the system drive. Connect as above.
2. Choose **Backup & Extract → Back up & extract → Start backup**. The app checks the body and temporarily switches USB to service mode. Keep the camera connected and on while the app shows the MiB received.
3. Once the camera returns to Mass Storage, extraction starts automatically. The progress bar counts decoded TPZL entries. At Backup saved, wait for the access lamp to go out and safely eject.
4. Choose **Show results**. The folder contains `application.img` for the application partition and `summary.txt` for the summary. Open the `rx1-…` subfolder for the files and `report.json`. Import photos separately.

### From existing files

Choose **Open image** for `application.img`, TPZL, ext2, ZIP or TAR. Use All files for files without an extension. Choose **Open folder** for a directory already extracted. This works without a camera or USB driver.

![Example screen based on the observed 16/17 result](images/en-result.png)

**What does 16/17 mean?** The list covers 17 targets. This camera image yielded all 16 libraries and lacked `key_config.bin`. Keep the image. Scroll to see file purposes and open `report.json` for source paths.

Each run creates a new folder in `%LOCALAPPDATA%\sony-rx1-extras\research-output`. Paste that path into File Explorer to find previous results. After an interrupted transfer, leave the `.part` file alone and wait for Mass Storage before retrying. If `application.img` exists, retry extraction offline.

## 4　Enable and try the wheel

Wheel control requires firmware 1.00 and product code `0080812110`. Choose **Wheel ISO → Detect camera** and wait for USB to reconnect.

![The middle button becomes available after detection](images/en-original.png)

At **Original wheel · Ready**, choose **Enable wheel ISO → Enable**. Keep the camera on and connected until the operation finishes. If the wheel is already enabled, continue to the shooting test.

![Example screen after enabling the wheel](images/en-active.png)

1. After the enabled message appears, wait for the access lamp to go out, safely eject the camera and unplug it.
2. Set the mode dial to **A**. Press Fn, select ISO 400, confirm and leave the menu.
3. Turn the **DISP** wheel beside the screen one click and back. ISO should change and return to 400.
4. Select Auto ISO via Fn. Leave the menu and repeat. Open ISO again to check that AUTO is still selected.

The screenshots illustrate the app states. If your result differs, note the shooting mode, starting ISO, direction and final value.

## 5　Restore the wheel

Reconnect the same body on the original PC and Windows account. Choose **Detect camera → Restore wheel → Restore**. Wait for **Original wheel restored**. The current ISO and colors stay as they were.

After a battery swap, detect again. At the original setting you can re-enable the shortcut. Keep the recovery record at `%LOCALAPPDATA%\sony-rx1-extras\pending.json` after an interruption.

## USB

Match the message on screen to the table. **Quick guide → USB help** is also available offline.

| Message | What to do |
| --- | --- |
| Connect your RX1 | Turn on the camera. Use a data cable and a direct port. Detect again. |
| Check USB mode | Disconnect, change Auto or MTP to Mass Storage and reconnect. |
| USB library missing | Get the Windows .7z archive from [libusb releases](https://github.com/libusb/libusb/releases/latest). Extract the 64-bit `libusb-1.0.dll` into the `runtime` folder next to RX1.exe and reopen the app. |
| Check the USB driver | Close other camera tools. Press Win + X, open Device Manager and identify the entry that appears when you connect the RX1. See below. |
| Check wheel compatibility | Check Version in Setup. Wheel control targets DSC-RX1, firmware 1.00, product code 0080812110. |
| Interrupted change | Wait for USB to return, detect again and choose Restore wheel. |
| Check the recovery record | Return to the original PC and account. Keep the file and follow [recovery](field-notes.en.md). |

### Photos transfer but the app reports a driver problem

Photo import confirms the cable carries data. Windows also needs to allow libusb to communicate with the camera. In Device Manager, open the camera's properties, then **Details → Hardware Ids**. Note the current driver so you can restore it for photo imports.

If Windows only has the storage driver, follow the [libusb Windows guide](https://github.com/libusb/libusb/wiki/Windows) with [Zadig](https://zadig.akeo.ie/). Choose Options → List All Devices. Select WinUSB for the RX1 only when both the camera name and USB ID **054C / 052C** match. A driver change may affect Explorer photo imports. To return to the previous driver use **Driver → Roll Back Driver** in Device Manager or select your recorded driver from the compatible drivers list. Stop if the device identity is unclear.

[Build and development](build.en.md) · [Report an issue](https://github.com/yupia1337-crypto/sony-rx1-extras/issues)
