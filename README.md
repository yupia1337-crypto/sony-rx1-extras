# RX1 Extras · 背盘 ISO 与应用分区备份

[English](README.en.md) · **[下载 Windows 便携版 1.01.00](https://github.com/yupia1337-crypto/sony-rx1-extras/releases/download/v1.01.00/sony-rx1-extras-1.01.00-win-x64.zip)** · [全部版本](https://github.com/yupia1337-crypto/sony-rx1-extras/releases)

在 Windows 10/11 x64 上使用初代 Sony DSC-RX1。下载 ZIP，右键选择「全部解压」，打开 RX1 文件夹，双击 **RX1.exe**。右上角可以切换语言。

| 我要做什么 | 在窗口顶部选择 | 适用范围 |
| --- | --- | --- |
| 保存应用分区并提取研究文件 | 备份与解包 → 备份并解包 | 固件 1.00 · `0080812110` / `0080812147` |
| 从电脑上的文件提取 | 备份与解包 → 打开镜像或打开文件夹 | 无需相机 |
| 取景时转动 DISP 圆盘调 ISO | 背盘 ISO → 检测相机 | 固件 1.00 · `0080812110` |

## 备份与解包

![备份和离线解包入口](docs/images/zh-backup.png)

相机选择 **MENU → 设定菜单第 3 页 → USB 连接 → 海量存储器**，接上数据线。点击「备份并解包」，确认后保持连接。程序保存 `application.img`，自动提取并列出找到的文件。点「查看结果文件夹」就能找到镜像和报告。照片需要另外导入。

**实机记录**　产品代码 `0080812147` 的 RX1 通过备份脚本读回 95 MiB。新版桌面程序离线打开这份镜像，找到全部 16 个库。清单第 17 项 `key_config.bin` 在该分区中未找到。

## 背盘直调 ISO

![橙色圆圈标出 DISP 背盘](docs/images/zh-absent.png)

在支持的机身上，检测通过后点击「启用背盘 ISO」。固定 ISO 每格约 1/3 档，AUTO 保持自动。换电后重新检测。首次使用可先点「离线演示」。

## 使用与开发

- [图文使用教程与 USB 帮助](docs/use.md) · [实机记录](docs/field-notes.md)
- [解包与 17 项文件说明](https://github.com/yupia1337-crypto/sony-rx1-extras/blob/main/docs/research/unpack.md) · [一键构建和代码入口](docs/build.md)
- [逆向研究手册](https://github.com/yupia1337-crypto/sony-rx1-extras/blob/main/docs/research/README.md) · [功能映射](https://github.com/yupia1337-crypto/sony-rx1-extras/blob/main/docs/research/mapping.md) · [实验记录](https://github.com/yupia1337-crypto/sony-rx1-extras/blob/main/docs/research/experiments.md) · [待解决问题](https://github.com/yupia1337-crypto/sony-rx1-extras/blob/main/docs/research/questions.md)
- [一起研究换电保留](https://github.com/yupia1337-crypto/sony-rx1-extras/issues/1) · [参与开发](CONTRIBUTING.md) · [Android OTG](android/) · [配色实验](color/)

由 [yupia1337-crypto](https://github.com/yupia1337-crypto) 维护。感谢 [huchenz1/sony-rx1-ram-unlock](https://github.com/huchenz1/sony-rx1-ram-unlock) 和 [ma1co/Sony-PMCA-RE](https://github.com/ma1co/Sony-PMCA-RE) 提供的机型检查、解包参考和相机通信接口。 [MIT](LICENSE)
