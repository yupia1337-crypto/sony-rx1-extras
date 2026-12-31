# RX1 Extras · 背盘直调 ISO

[English](README.en.md)  ·  **[下载 Windows 便携版 1.00.00](https://github.com/yupia1337-crypto/sony-rx1-extras/releases/download/v1.00.00/sony-rx1-extras-1.00.00-win-x64.zip)**  ·  [全部版本](https://github.com/yupia1337-crypto/sony-rx1-extras/releases)

[从目录、ZIP/TAR、TPZL 应用分区备份或 ext2 镜像一键提取 17 个研究文件](https://github.com/yupia1337-crypto/sony-rx1-extras/blob/main/docs/research/unpack.md) · 源码内含 `Unpack.cmd`

取景时直接转动机背的 **DISP 圆盘** 调整 ISO。固定 ISO 每格约 1/3 档，AUTO 保持自动，M 档右上旋钮照常调快门。

| 我想做什么 | 从这里开始 |
| --- | --- |
| 在相机上使用 | [图文教程 · 连接、启用、试拍和恢复](docs/use.md) |
| 修改功能 | [开发教程 · 一键构建、源码地图和第一个改动](docs/build.md) |
| 提取研究文件 | [解包教程 · 把自己的目录、归档、TPZL 分区备份或 ext2 镜像拖到 Unpack.cmd](https://github.com/yupia1337-crypto/sony-rx1-extras/blob/main/docs/research/unpack.md) |
| 接着做逆向研究 | [五分钟离线复查](https://github.com/yupia1337-crypto/sony-rx1-extras/blob/main/docs/research/README.md) · [功能映射](https://github.com/yupia1337-crypto/sony-rx1-extras/blob/main/docs/research/mapping.md) · [实验记录](https://github.com/yupia1337-crypto/sony-rx1-extras/blob/main/docs/research/experiments.md) |
| 研究换电后保留设置 | [实测记录](docs/field-notes.md) · [待解决问题与报告模板](https://github.com/yupia1337-crypto/sony-rx1-extras/blob/main/docs/research/questions.md) · [参与讨论](https://github.com/yupia1337-crypto/sony-rx1-extras/issues/1) |

![中英文图形界面，橙色圆圈标出背盘位置](docs/images/zh-absent.png)

## 第一次用

1. [下载便携版 ZIP](https://github.com/yupia1337-crypto/sony-rx1-extras/releases/download/v1.00.00/sony-rx1-extras-1.00.00-win-x64.zip)，右键选 **全部解压**。打开 `RX1` 文件夹，双击 **RX1.exe**。点「离线演示」试试转一格的效果。
2. 相机按 **MENU → 设定菜单第 3 页 → USB 连接 → 海量存储器**。开机，用数据线连接电脑。第一次连接若提示驱动问题，见[USB 帮助](docs/use.md#usb)。
3. 点击 **检测相机**。显示「原厂背盘 · 可以启用」后，点击 **启用背盘 ISO** 并确认。
4. 看到「背盘 ISO 已启用」，等读写灯熄灭再安全弹出。选 A 档、ISO 400，退出菜单，转动上图橙色圈出的圆盘。

适用于 Windows 10/11 x64，初代 DSC-RX1、固件 1.00、产品代码 `0080812110`。工具会在检测时核对机型和版本。功能保存在运行内存中，换电后先重新检测。要撤回，请在原电脑、原账户下检测同一台相机，再选「恢复原厂背盘」。

## 项目与实测

原型已在一台初代 RX1 上试过 P/A/S/M 固定 ISO 调节、A 档 AUTO 和 M 档快门控制。1.00.00 新增中英文窗口，已完成界面和离线检查，欢迎反馈[真机结果](https://github.com/yupia1337-crypto/sony-rx1-extras/issues)。

本项目由 [yupia1337-crypto](https://github.com/yupia1337-crypto) 维护。感谢 [huchenz1 的 sony-rx1-ram-unlock](https://github.com/huchenz1/sony-rx1-ram-unlock) 提供机型检查和地址转换接口，以及 [ma1co 的 Sony-PMCA-RE](https://github.com/ma1co/Sony-PMCA-RE) 提供相机通信接口。背盘映射、AUTO 保护、单独恢复、图形界面和测试由本项目提供。

[安卓 OTG 属性检查](android/) · [直闪 LUT 和配色实验](color/) · [贡献指南](CONTRIBUTING.md) · [MIT](LICENSE)
