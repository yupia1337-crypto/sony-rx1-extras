# 从源码构建 Sony RX1 Extras

[English](build.en.md) · [背盘使用说明](../README.md) · [实测和恢复](field-notes.md)

## 第一次构建

1. 使用 Windows 10 22H2 或 Windows 11 的 64 位电脑。[下载源码 ZIP](https://github.com/yupia1337-crypto/sony-rx1-extras/archive/refs/heads/main.zip)，右键选“全部解压”。示例目录为 `C:\RX1`。
2. 打开能看到 `README.md` 和 `Build.cmd` 的文件夹。双击 **Build.cmd**。第一次需要联网，构建过程中相机可以一直放在一边。
3. 看到 **构建成功** 后，打开 `dist\RX1\RX1.exe`。输入 **1** 回车，查看模拟效果。
4. 若要复制到另一台电脑，带走 `dist` 下的 **win-x64.zip**，整包解压后运行。请将 EXE 与同目录的运行环境放在一起。

## 先试模拟，再连相机

模拟器先显示 `Original → Active → Original`，表示从原厂状态启用功能再撤回。随后显示 `400 → 500`、`500 → 640`、`AUTO → AUTO`。这些数据来自模拟器。

每次打开 EXE 选择一项。选项 1 和 2 可以在相机断开时使用。

| 选项 | 操作 | 怎样判断结果 |
| --- | --- | --- |
| 1 | 模拟背盘调节 | 观察上面的 ISO 变化 |
| 2 | 检查环境 | 看到 libusb 是否可用 |
| 3 | 查看相机状态 | `Original` 可以加载，`Active` 可以开始试拍，`Incomplete` 先撤回 |
| 4 | 启用背盘 ISO | 只在 `Original` 时使用。等到 `Active` 和 USB 恢复提示 |
| 5 | 恢复原厂背盘 | 在原电脑、原账户下连接同一机身，恢复后再选 3 确认 |

选项 3 到 5 需要输入 `YES` 确认。适用机型为初代 DSC-RX1，固件 1.00，产品代码 `0080812110`。准备好电量充足的电池和数据线，将 USB 连接设为“大容量存储”，只连接一台相机。等待 `Camera returned to USB mass storage.` 且读写灯熄灭后再安全弹出。

试拍时选 A 档、ISO 400，退出菜单。机背 DISP 圆盘正反各转一格，确认 ISO 变化后回到 400。再试 AUTO，正反转动后应仍为 AUTO。换电后先选 3 查看状态。

## 想改代码，从哪里看起？

用 [VS Code](https://code.visualstudio.com/) 打开解压后的**源码根目录**。选“终端 → 新建终端”，使用 PowerShell。第一次运行过 `Build.cmd` 后，下文的 Python 已经准备好。

| 想做什么 | 先打开 | 再看 |
| --- | --- | --- |
| 理解 ISO 步进 | `wheel/iso_step.py` 中的 `target_iso` | `wheel/test_iso_step.py` 的固定档、AUTO 和边界用例 |
| 研究背盘和 AUTO 保护 | `wheel/test_all_modes.py` 中的 `test_order` | `wheel/rx1_all_modes.py` 的 `ORDER` 和 `run` |
| 研究换电后如何保留 | [实测记录](field-notes.md)和 [Issue #1](https://github.com/yupia1337-crypto/sony-rx1-extras/issues/1) | `test_reapply_after_camera_reset` 模拟机身重置后重新加载 |
| 调整启动菜单和构建 | `tools/Launcher.cs`、`tools/launch.py` | `Build.cmd` 和 `tools/build.py` |
| 做配色 | [配方说明](../color/README.md)和 `color/pasm_profile.py` | `color/test_profiles.py` |
| 改安卓 OTG 工具 | 在 [Android Studio](https://developer.android.com/studio) 打开 `android` | `MainActivity.java` 负责界面，`StandardPhotoCheck.java` 负责属性读取 |

### 第一个练习：从 ISO 400 转一格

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

`--ci` 和双击使用相同的构建流程，结束后自动退出。便携版的 `RX1.exe check`、`RX1.exe demo` 可用于自动检查。直接传入 `status`、`apply`、`restore` 会立即执行对应操作，首次使用建议走菜单。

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
| 选项 2 提示找不到 libusb | 对照 [libusb 的 Windows 说明](https://github.com/libusb/libusb/wiki/Windows)和[原项目准备步骤](https://github.com/huchenz1/sony-rx1-ram-unlock/blob/main/README_zh.md)，准备 64 位运行库与相机驱动后再检查 |
| 读到 Incomplete 或连接中断 | 保留 `%LOCALAPPDATA%\sony-rx1-extras\pending.json`，按[恢复步骤](field-notes.md)操作 |
