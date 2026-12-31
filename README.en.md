# RX1 Extras · Wheel ISO and application backup

[中文](README.md) · **[Download for Windows 1.01.00](https://github.com/yupia1337-crypto/sony-rx1-extras/releases/download/v1.01.00/sony-rx1-extras-1.01.00-win-x64.zip)** · [All releases](https://github.com/yupia1337-crypto/sony-rx1-extras/releases)

For the original Sony DSC-RX1 on Windows 10/11 x64. Download the ZIP, choose Extract All, open the RX1 folder and double-click **RX1.exe**. Switch languages at the top right.

| Task | Choose at the top | Compatibility |
| --- | --- | --- |
| Save the application partition and extract files | Backup & Extract → Back up & extract | Firmware 1.00 · `0080812110` / `0080812147` |
| Extract from local files | Backup & Extract → Open image or Open folder | No camera required |
| Turn the DISP wheel to change ISO | Wheel ISO → Detect camera | Firmware 1.00 · `0080812110` |

## Backup & Extract

![Camera and offline options](docs/images/en-backup.png)

Set **MENU → Setup page 3 → USB Connection → Mass Storage** and connect a data cable. Choose Back up & extract and confirm. Keep the camera connected. The app saves `application.img`, extracts the files and lists the results. Choose Show results to find the image and report. Import photos separately.

**Camera result** — The backup script read 95 MiB from an RX1 with product code `0080812147`. The new desktop workflow opened that image offline and found all 16 libraries. The partition lacked the 17th item, `key_config.bin`.

## Rear-wheel ISO

![Orange ring around the rear DISP wheel](docs/images/en-absent.png)

On a compatible body, choose Enable wheel ISO after detection. Each click changes fixed ISO by about a third of a stop. AUTO stays on AUTO. Detect again after changing the battery. Try Offline demo first.

## Guides and development

- [Illustrated guide and USB help](docs/use.en.md) · [Field notes](docs/field-notes.en.md)
- [Extraction and all 17 file descriptions](https://github.com/yupia1337-crypto/sony-rx1-extras/blob/main/docs/research/unpack.en.md) · [Build and code map](docs/build.en.md)
- [Research handbook](https://github.com/yupia1337-crypto/sony-rx1-extras/blob/main/docs/research/README.en.md) · [Function map](https://github.com/yupia1337-crypto/sony-rx1-extras/blob/main/docs/research/mapping.en.md) · [Experiments](https://github.com/yupia1337-crypto/sony-rx1-extras/blob/main/docs/research/experiments.en.md) · [Open questions](https://github.com/yupia1337-crypto/sony-rx1-extras/blob/main/docs/research/questions.en.md)
- [Help keep wheel ISO after battery swaps](https://github.com/yupia1337-crypto/sony-rx1-extras/issues/1) · [Contributing](CONTRIBUTING.md) · [Android OTG](android/) · [Color experiments](color/)

Maintained by [yupia1337-crypto](https://github.com/yupia1337-crypto). Thanks to [huchenz1/sony-rx1-ram-unlock](https://github.com/huchenz1/sony-rx1-ram-unlock) and [ma1co/Sony-PMCA-RE](https://github.com/ma1co/Sony-PMCA-RE) for model checks, extraction references and camera communication. [MIT](LICENSE)
