# Sony RX1 Extras · 背盘直调 ISO

**初代 DSC-RX1 的背面控制盘可以在取景时直接调 ISO。** 选好固定 ISO 后，转动背面的 DISP 圆盘即可逐档调整。选择 AUTO 后，普通取景中转动背盘应保持 AUTO。右上旋钮保留原来的功能。

[English](README.en.md) · [下载源码 ZIP](https://github.com/yupia1337-crypto/sony-rx1-extras/archive/refs/heads/main.zip) · [中文构建教程](docs/build.md) · [Build guide](docs/build.en.md) · [实测与限制](docs/field-notes.md) · [参与换电保留研究](https://github.com/yupia1337-crypto/sony-rx1-extras/issues/1) · [MIT](LICENSE)

## 直接使用 Windows 便携版

**[下载 Windows x64 便携版 0.06.00（12.4 MiB）](https://github.com/yupia1337-crypto/sony-rx1-extras/releases/download/v0.06.00/sony-rx1-extras-0.06.00-win-x64.zip)** · [最新发布](https://github.com/yupia1337-crypto/sony-rx1-extras/releases/latest)

右键选择“全部解压”，打开 `RX1\RX1.exe`，选 **1** 试用模拟器。便携版已包含 Python，保留整个文件夹即可。连接相机前先选 **2** 检查 libusb，再看[相机操作步骤](docs/build.md)。

## 从源码构建 · 0.06.00

1. 在 Windows 10/11 x64 上[下载源码](https://github.com/yupia1337-crypto/sony-rx1-extras/archive/refs/heads/main.zip)，右键选择“全部解压”，打开含有 `Build.cmd` 的文件夹。
2. **双击 `Build.cmd`**。首次联网自动准备 Python 和依赖，运行测试，再生成便携版。构建时无需连接相机或提供固件。
3. 看到“构建成功”后，双击 **`dist\RX1\RX1.exe`**，输入 **1** 回车。看到 `400 → 500`、`500 → 640` 和 `AUTO → AUTO`，模拟就跑通了。

要换一台电脑使用，复制 `dist\sony-rx1-extras-0.06.00-win-x64.zip` 并完整解压。想改代码，从[ISO 步进练习和工具清单](docs/build.md)开始。

> **兼容范围**　Windows，初代 DSC-RX1，固件 1.00，产品代码 `0080812110`。其他版本会中止。原型在一台初代 RX1 上完成了部分实拍操作，便携版 0.06.00 已通过离线测试，尚待独立真机复验。
>
> **临时生效**　加载时仅修改运行内存。换电后需重新加载。操作会切换 USB 工作模式，请使用充足电量和可靠的数据线，关闭占用相机的软件，等待相机恢复大容量存储再拔线。请勿混用其他修改背盘或 ISO 菜单的工具。

## 在相机上使用

### 1. 检查电脑

打开 `RX1.exe` 选 **2**，确认能找到 libusb。需要准备驱动时看[构建教程](docs/build.md)。每次打开程序选择一项，涉及相机的操作会提示输入 `YES` 确认。

### 2. 查看状态并加载

将 USB 连接设为“大容量存储”，只连接一台 RX1。选 **3** 查看状态。

| 状态 | 下一步 |
| --- | --- |
| `Original` | 再次打开工具，选 **4** 启用背盘 ISO |
| `Active` | 已启用，直接试拍 |
| `Incomplete` | 保留恢复记录，按第 4 步撤回 |
| 机型、固件或布局检查失败 | 停止操作，记录报错并隐去个人信息 |

看到 `Active` 和 `Camera returned to USB mass storage.` 后，等读写灯熄灭，再安全弹出并拔线。

### 3. 试拍

1. A 档，按 Fn 选择固定 ISO 400，退出所有菜单。
2. 背盘向一个方向轻转一格，再反转一格，检查 ISO 变化并返回 400。
3. 选择 ISO AUTO，退出菜单，正反各转一格，重新打开 ISO 确认仍为 AUTO。
4. M 档确认右上旋钮仍调快门。遇到异常请停止试拍并撤回。

### 4. 单独撤回

在同一台电脑、同一 Windows 用户下重新连接同一台相机，选 **5**。完成后选 **3**，确认状态回到 `Original`。

撤回只恢复本项目的背盘映射和 ISO 顺序，保留当前 ISO 值与配色。请保管 `%LOCALAPPDATA%\sony-rx1-extras\pending.json`，无需上传它。连接中断时先查状态。若记录丢失或配置不匹配，请勿伪造记录，先查看[恢复说明](docs/field-notes.md)。

## 征集帮助 · 换电后保留背盘设置

原型曾在普通关机后保留，但取出电池后失效。我们希望在保留 AUTO 保护的同时，让背盘调节跨换电继续工作。欢迎在 [Issue #1](https://github.com/yupia1337-crypto/sony-rx1-extras/issues/1) 分享已有观察和可撤回的方案。没有相机也可以贡献模拟测试。

## 其他工具

- [安卓 OTG 属性检查](android/) · 手机只读查询，独立使用。
- [色彩实验](color/) · YUPIA CLUB FLASH 桌面 LUT、阳桃配方和留红试验记录。
- [开发与验证](CONTRIBUTING.md) · 本地测试命令、项目分工和提交建议。

## 致谢

这是 [huchenz1/sony-rx1-ram-unlock](https://github.com/huchenz1/sony-rx1-ram-unlock) 的独立配套扩展，由 [yupia1337-crypto](https://github.com/yupia1337-crypto) 维护。加载器调用原项目的机型检查和地址转换接口，以及 [ma1co/Sony-PMCA-RE](https://github.com/ma1co/Sony-PMCA-RE) 的相机通信接口。背盘调节、AUTO 保护、单独撤回和测试由本项目提供。无需先加载其他解锁功能。
