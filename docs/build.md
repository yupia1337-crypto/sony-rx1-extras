# 开发 RX1 Extras

[English](build.en.md) · [只想拍照？打开使用教程](use.md) · [下载源码 ZIP](https://github.com/yupia1337-crypto/sony-rx1-extras/archive/refs/heads/main.zip)

[应用分区备份与解包](research/unpack.md) · [实机验证](field-notes.md)

## 先跑起来

1. Windows 10/11 x64 上将源码 ZIP 全部解压到本地目录，例如 `C:\RX1`。用 [VS Code](https://code.visualstudio.com/) 打开包含 `Build.cmd` 的文件夹。
2. 双击 **Build.cmd**。首次联网自动准备 Python 和依赖，编译窗口，检查两种语言的界面，再跑背盘、配色、备份与解包测试。相机可以保持断开。
3. 打开 **dist\RX1\RX1.exe**，点「离线演示 → 模拟转一格」。确认 ISO 400 变成 500。右上角可以切换语言。
4. 在 VS Code 里选“终端 → 新建终端”，使用 PowerShell。在源码根目录运行下方命令。修改源码后重新构建，`dist` 下的文件由构建脚本生成。

```powershell
.\Build.cmd --ci
.\dist\RX1\RX1-cli.exe demo
```

看到 `Original → Active → Original`，表示模拟相机完成了启用、回读和撤回。图形界面的离线演示用于说明 ISO 步进，命令行的 demo 还会验证模拟设备数据。

## 选一个入口

| 想改什么 | 先看哪个文件 | 怎么验证 |
| --- | --- | --- |
| 窗口布局与背盘图 | `tools/Main.xaml` | 构建后打开 `build/screens/zh-absent.png` |
| 中英文界面与确认框 | `tools/Window.cs` · `tools/Archive.cs` · `tools/Main.xaml` | `tools/Review.cs` · 25 种背盘状态、8 种备份状态和 7 个弹窗 |
| USB 环境和错误提示 | `tools/desktop.py` 的 `environment`、`classify` | `wheel/test_desktop.py` |
| ISO 数值和边界 | `wheel/iso_step.py` 的 `target_iso` | `wheel/test_iso_step.py` |
| 真机背盘和 AUTO 保护 | `wheel/rx1_all_modes.py` 的 `ORDER`、`run` | 从 `wheel/test_all_modes.py` 的 `test_order` 开始 |
| 断线恢复、换电重载 | `checkpoint`、`restore`、`archive_reset` | `test_disconnect_and_second_interruption`、`test_reapply_after_camera_reset` |
| 研究文件提取、应用分区读取 | `tools/unpack.py` 的 `collect`、`NAMES`、`PURPOSE` · `tools/rx1_image.py` | `python -B tools/test_unpack.py` |
| 安卓应用或配色 | [Android Studio 工程](../android/) · [配方和 LUT](../color/) | 见下方可选构建和配色测试 |

## 第一个改动：改按钮文字并看到成品

在 `tools/Window.cs` 中搜索 `B("Demo").Content`，把「离线演示」改成「试转背盘」，将同一行的 `Offline demo` 改成 `Try the wheel`。保存后运行 `.\Build.cmd --ci`。查看 `build/screens/zh-absent.png` 与 `en-absent.png`，然后打开新生成的 RX1.exe，切换语言核对按钮。此练习只改文字，便于第一次熟悉从编辑到构建的过程。

## 点「启用背盘 ISO」后发生了什么？

```mermaid
flowchart TD
  A["Main.xaml 与 Window.cs · 检测、确认"] --> B["desktop.py · 环境、恢复记录、状态翻译"]
  B --> C["rx1.py · 机型检查与连接"]
  C --> D["rx1_all_modes.py · 检查、启用、回读"]
  D --> E["恢复 USB 后返回窗口"]
  C --> F["上游 RX1 项目与 Sony-PMCA-RE"]
  D --> G["pending.json · 恢复记录"]
```

窗口启动先做只读环境检查。点击检测后，`desktop.py` 调用 `rx1.execute`。用户确认启用后，`apply` 会进入核心沿用的 `test` 分支，这个分支会写入相机 RAM。离线测试传入 `Table` 模拟设备。ISO 数值模型单独服务于规则练习，真机使用相机原有步进列表。检测和启用都会重新核对机身。恢复操作会先撤背盘映射，再恢复原来的 ISO 顺序。

[原项目](https://github.com/huchenz1/sony-rx1-ram-unlock)提供机型检查和地址转换，[Sony-PMCA-RE](https://github.com/ma1co/Sony-PMCA-RE)提供 USB 通信。修改背盘行为从本仓库的 `wheel` 目录入手。改动依赖或打包清单时看 `tools/build.py`。

## 第二个练习：验证固定 ISO 与 AUTO

打开 `wheel/iso_step.py`，在 `FIXED_ISOS` 里找到 400，它的下一个值是 500。以下命令直接运行源码里的数值模型。

```powershell
$py = '.\build\python-3.13.12\python.exe'
& $py -B -c "import sys; sys.path.insert(0,'wheel'); from iso_step import target_iso,FIXED_ISOS; print(target_iso(400,FIXED_ISOS,1))"
```

结果应为 `500`。把最后的步数从 `1` 改成 `2`，再运行，结果应为 `640`。把 `400` 换成 `'AUTO'`，结果保持 `AUTO`。数值模型用于理解规则，真机加载使用 `rx1_all_modes.py` 的原厂菜单顺序。

改完源码，按模块复测，再双击 `Build.cmd` 更新成品。下面命令沿用上一步的 `$py`。

```powershell
& $py -B -X utf8 -m unittest discover -s wheel -v
& $py -B -X utf8 -m unittest discover -s color -v
.\Build.cmd --ci
```

使用 `RX1-cli.exe check` 和 `RX1-cli.exe demo` 可做命令行检查。命令行的 `status`、`apply` 和 `restore` 会直接执行相机操作。日常使用推荐双击 `RX1.exe`，按图形界面的确认提示操作。

## 备份按钮到文件清单

在 **备份与解包** 中选 **备份并解包** 从相机读取，或选 **打开镜像**、**打开文件夹** 处理本地文件。点 **查看结果文件夹** 查看本次输出。

1. 从 `tools/Archive.cs` 的 `RunArchive` 进入。它启动便携包里的 `desktop.py`，逐行接收 JSON。`read` 显示实际字节数，`decode` 显示已处理条目数。
2. `tools/archive_ui.py` 分派 `backup` 和 `extract`。后者直接读本地文件。`tools/backup_rx1.py` 中的 `backup_session` 单独检查机型和固件，`backup` 在退出相机会话后调用解包器。
3. 运行 `.\Build.cmd --ci`，在 `build/screens` 查看双语截图。构建会用便携环境执行 62 项离线测试，其中 26 项覆盖备份和解包。新增或修改结果字段时同步修改 `tools/test_archive_ui.py` 和 `tools/Archive.cs` 的 `Job`。

实机备份脚本在产品代码 `0080812147`、固件 1.00 的初代 RX1 上读回 95 MiB。1.01.00 桌面程序离线打开同一份镜像，提取到全部 16 个共享库。`key_config.bin` 在该分区中未找到。

## 离线解包与文件提取

`Unpack.cmd` 调用 `tools/unpack.py`，按内容识别目录、ZIP/TAR、TPZL 应用分区备份和 ext2 镜像。TPZL 解码与 ext2 只读扫描在 `tools/rx1_image.py`，只依赖 Python 标准库，源码 ZIP 不含 `deps/` 也能运行。提取规则集中在 `tools/unpack.py` 的 `NAMES`、`PURPOSE` 和 `collect`，结果和清单写入 `research-output/rx1-…/`。

```powershell
python -B -X utf8 tools\unpack.py "D:\RX1\nflasha8"
python -B tools\test_unpack.py
```

增加研究文件时，在 `NAMES` 和 `PURPOSE` 中登记，再在 `tools/test_unpack.py` 补一份合成样本。修改 TPZL 或 ext2 读取时，同时覆盖正常提取、缺失、重名、损坏输入和全新源码目录独立运行。输入格式、报告字段和后续研究线索见[解包教程](research/unpack.md)；上游实现来源和许可说明见 `tools/rx1_image.py` 文件头。

## 换电保留研究

从[逆向研究手册](https://github.com/yupia1337-crypto/sony-rx1-extras/blob/main/docs/research/README.md)运行三条命令，核对两种 AUTO 和四个固定档端点。再读[四组对照实验](https://github.com/yupia1337-crypto/sony-rx1-extras/blob/main/docs/research/experiments.md#e2)，看为什么只恢复背盘映射会让 AUTO 跳到 50。

先读 [实测记录](field-notes.md) 和 [Issue #1](https://github.com/yupia1337-crypto/sony-rx1-extras/issues/1)。目前已验证重新加载能恢复临时映射。研究目标是取出电池两次，重新开机后仍能用背盘调固定 ISO，AUTO 保持自动，同时保留快门、回放和原有配色。欢迎提交原厂菜单观察、离线复现和撤回测试。

## 构建环境

- 默认使用 Windows 自带的 curl、tar 和 .NET Framework 4.8 C# 编译器，自动下载 [Python 3.13.12 x64 嵌入版](https://www.python.org/downloads/release/python-31312/)、[PyUSB 1.3.1](https://pypi.org/project/pyusb/1.3.1/) 和 [PyCryptodomeX 3.24.2](https://pypi.org/project/pycryptodomex/3.24.2/)。
- 首次构建从 GitHub 下载 [sony-rx1-ram-unlock 的 main 分支](https://github.com/huchenz1/sony-rx1-ram-unlock)和 [Sony-PMCA-RE 的 master 分支](https://github.com/ma1co/Sony-PMCA-RE)。上游分支会更新。保留 `build\cache` 可复用同一批文件并离线重建。要换用新版本，请先把缓存目录改名留存。
- 构建先在临时目录编译，运行背盘、配色、模拟加载和撤回检查，成功后更新 `dist\RX1`。旧目录保存在 `build\previous-*`。修改项目文件请在源码目录进行。
- 经常改 Python 的开发者也可以安装 Git 和 Python 3.10+，运行 `.\setup.ps1` 建立独立的 `.venv`，然后执行 `.\.venv\Scripts\python.exe rx1.py check`。这个开发环境与双击构建的缓存分开。

## 可选：同时构建安卓应用和 ARM 原型

默认双击只需要 Windows 环境。要做手机和 ARM 开发，再准备以下工具。

1. 安装 JDK 17，确保在终端能运行 `javac -version`。在 Android Studio 的 **Tools → SDK Manager** 中安装 Android SDK Platform 34、Build-Tools 34.0.0、Command-line Tools (latest) 和 [NDK (Side by side)](https://developer.android.com/studio/projects/install-ndk)。ARM 原型用 NDK r27d 测过。
2. 把 `ANDROID_HOME` 设为 SDK Manager 显示的 SDK 目录。若还没有 `%USERPROFILE%\.android\debug.keystore`，先用 Android Studio 打开 `android` 并构建一次 debug APK，生成本机调试签名。
3. 在源码根目录运行以下命令。独立安装的 NDK 可以把 `RX1_LLVM_BIN` 指向包含 `clang.exe` 的目录。

```powershell
$env:ANDROID_HOME = "$env:LOCALAPPDATA\Android\Sdk"
.\Build.cmd --all
```

| 需要的成品 | 单独构建命令 | 输出位置 |
| --- | --- | --- |
| Windows 背盘工具 | `.\Build.cmd --ci` | `dist\RX1\RX1.exe` 和便携 ZIP |
| 安卓属性检查 | `.\tools\build-extras.ps1 -Target android` | `dist\android\RX1-Photo-Info-0.04.04.apk` |
| ARM 离线原型 | `.\tools\build-extras.ps1 -Target arm` | `dist\arm\` 中的三个 .o 目标文件 |

安卓应用用来查看相机属性。ARM 目标文件供电脑端编译研究。背盘调节使用 Windows 工具。

## 遇到问题

| 看到什么 | 下一步 |
| --- | --- |
| 下载报错、超时 | 确认能访问 python.org、pypi.org、files.pythonhosted.org 和 codeload.github.com，再双击重试 |
| 压缩包读取失败 | 把 `build\cache` 中提示的文件移到别处，再次构建以重新下载 |
| 更新成品时提示访问被拒绝 | 退出旧的 RX1 工具，关闭占用文件的程序，再从本地可写目录构建 |
| 窗口提示找不到 libusb | 对照 [libusb 的 Windows 说明](https://github.com/libusb/libusb/wiki/Windows)和[原项目准备步骤](https://github.com/huchenz1/sony-rx1-ram-unlock/blob/main/README_zh.md)，准备 64 位运行库与相机驱动后再检查 |
| 上次操作未完成或连接中断 | 保留 `%LOCALAPPDATA%\sony-rx1-extras\pending.json`，按[恢复步骤](field-notes.md)操作 |
