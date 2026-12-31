# Contributing · 参与开发

[逆向研究手册](https://github.com/yupia1337-crypto/sony-rx1-extras/blob/main/docs/research/README.md) · [中文报告模板](https://github.com/yupia1337-crypto/sony-rx1-extras/blob/main/docs/research/questions.md#report) · [Research handbook](https://github.com/yupia1337-crypto/sony-rx1-extras/blob/main/docs/research/README.en.md) · [Report template](https://github.com/yupia1337-crypto/sony-rx1-extras/blob/main/docs/research/questions.en.md#report)

The main open question is [keeping rear-wheel ISO across battery swaps](https://github.com/yupia1337-crypto/sony-rx1-extras/issues/1). A reproducible observation or a failing simulator test is useful. Please separate actual hardware results from simulations, and keep personal and device data out of contributions.

## Build from a source ZIP · 从源码 ZIP 构建

[中文工具清单和第一个练习](docs/build.md) · [English tools and first exercise](docs/build.en.md)

Double-click `Build.cmd` for the portable Windows app. Run `.\Build.cmd --ci` for unattended builds. Optional Android and ARM builds use `.\Build.cmd --all` with the SDKs described in the guides.

The desktop app starts in [Gui.cs](https://github.com/yupia1337-crypto/sony-rx1-extras/blob/main/tools/Gui.cs). Its bilingual view and command bridge are in `tools/Window.cs` and `tools/desktop.py`. Use `RX1-cli.exe demo` in the portable folder to exercise the complete simulation. Both commands and screenshots are covered in the developer guides.

## Backup & Extract · 备份与解包

The desktop action starts in `tools/Archive.cs`. Match event fields with `tools/archive_ui.py`. Camera backup uses `tools/backup_rx1.py` and offline extraction goes directly to `tools/unpack.py`. Run `.\Build.cmd --ci` to include the bundled PMCA transfer test. The [field notes](docs/field-notes.en.md) separate the live script run from the desktop test.

从 `tools/Archive.cs` 的按钮进入，事件字段对应 `tools/archive_ui.py`。相机备份使用 `tools/backup_rx1.py`，离线输入直接交给 `tools/unpack.py`。运行 `.\Build.cmd --ci` 可在打包环境验证连续传输。见[实机与软件验证](docs/field-notes.md)。

## Checks without a camera

Run from the project root with Python 3.10 or later.

```console
python -B -m unittest discover -s wheel
python -B -m unittest discover -s color
python -B -m unittest discover -s tools
python -B wheel/demo.py
```

After the optional [Python developer setup](docs/build.en.md), run `.\.venv\Scripts\python.exe rx1.py check` to verify dependency imports. No camera session is opened. The setup script uses fresh default branches on first install and reuses existing folders thereafter. Upstream changes may alter compatibility.

- [rx1.py](rx1.py) handles the public Windows commands, model check and USB lifecycle.
- [wheel/rx1_all_modes.py](wheel/rx1_all_modes.py) owns the menu ordering, recovery journal and readbacks. [rx1_wheel.py](wheel/rx1_wheel.py) contains the shared wheel checks and the earlier test model. [iso_step.py](wheel/iso_step.py) is a separate numerical reference.
- [wheel/native](https://github.com/yupia1337-crypto/sony-rx1-extras/tree/main/wheel/native) contains **earlier offline C prototypes**. They target 32-bit ARM and are separate from the public Python loader. Check individual files with Clang, for example `clang --target=arm-none-eabi -march=armv6 -mthumb -mfloat-abi=soft -std=c11 -ffreestanding -Wall -Wextra -Werror -fsyntax-only wheel/native/rx1_iso.c`.
- [Android](android/) and [color](color/) are independent of wheel loading. Keep pull requests scoped to one component.
- [tools/unpack.py](tools/unpack.py) and [tools/rx1_image.py](tools/rx1_image.py) handle offline extraction from folders, archives, TPZL partitions and ext2 images. [tools/test_unpack.py](tools/test_unpack.py) covers synthetic fixtures and a standalone run from a fresh source folder.

Include your test environment, results and rollback steps. Try hardware-related changes with synthetic data first. Leave device dumps, vendor binaries, personal logs and keys out of submissions. This project uses the [MIT license](LICENSE). Both dependencies retain their own licenses.

请在变更说明里写明测试环境、实际结果和撤回方式。涉及硬件的修改请先用合成数据复现。不要提交设备转储、个人日志、厂商组件或密钥。项目采用 [MIT](LICENSE) 许可。两个上游项目独立维护，各自的许可见 [sony-rx1-ram-unlock](https://github.com/huchenz1/sony-rx1-ram-unlock/blob/main/LICENSE) 和 [Sony-PMCA-RE](https://github.com/ma1co/Sony-PMCA-RE/blob/master/LICENSE.txt)。
