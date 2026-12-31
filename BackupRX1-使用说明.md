# RX1 应用分区备份与自动解包

双击 [BackupRX1.cmd](BackupRX1.cmd) 即可备份。版本 0.01.01 接受初代 DSC-RX1 的产品代码 0080812110 和 0080812147，固件为 1.00。程序先显示机型、产品代码和固件，匹配后再进入服务模式。它只请求读取应用分区，原始镜像和提取结果写入电脑。机身照片、整机系统和背盘恢复记录不在本次备份范围内。

[English guide](docs/research/unpack.en.md) · [图形界面教程](docs/use.md)

## 操作

1. 准备充足电量和可传照片的 Micro USB 数据线。关闭 RX1 背盘工具及照片导入软件，电脑上预留至少 336 MiB 空间。
2. 在相机上选 **MENU → 设定菜单第 3 页 → USB 连接 → 海量存储器**，再连接电脑。只接这一台索尼相机。
3. 双击 **BackupRX1.cmd**。它会自动检查相机、临时切换 USB 服务模式并显示已收到的 MiB。保持供电和连接，等待读取结束。
4. 看到 `Camera returned to USB mass storage.` 表示程序检测到相机回到海量存储器模式。接下来在电脑上解包。等待程序给出结果目录，等相机读写灯熄灭后再安全弹出。
5. 打开 `research-output` 下本次的 `backup-日期-时间-随机后缀` 目录，先看 `summary.txt`。每次运行单独保存。

## 结果

| 文件 | 内容 |
| --- | --- |
| `application.img` | 完成读取后保留的原始分区数据。可拖到 [Unpack.cmd](Unpack.cmd) 再次离线提取 |
| `summary.txt` | 实际字节数、成功数量和逐项结果 |
| `rx1-…/report.json` | 17 项目标文件的状态、来源路径、用途和异常说明 |
| `rx1-…/` | 从本次输入中提取到的库和按键配置，见[文件用途](docs/research/unpack.md) |
| `application.img.part` | 读取或退出过程未完成，保留现场，下次运行会另建目录 |

**如何判断结果**　95 MiB 是[日版 J1 机主报告的样本长度](https://github.com/huchenz1/sony-rx1-ram-unlock/issues/1#issuecomment-8209117755)。17 项来自之前的机身采集清单。单个分区可能只包含其中一部分。`missing` 表示该项在本次输入中未找到，`duplicate` 表示有同名来源，工具会列出冲突路径。数量和长度只能说明本次读取与提取的情况，工具没有执行整机恢复测试。

退出码 0 表示成功提取全部 17 项且长度与参考样本一致。2 表示有缺项、冲突或长度差异。1 表示连接、读取、保存或解包失败。如果报错时已有 `application.img`，保留它供离线检查。出现驱动或连接模式提示时请看[USB 帮助](docs/use.md#usb)。如果窗口未提示相机已返回海量存储器，请先检查相机和 Windows 的连接状态，避免连续启动工具。

## 本地验证

仅检查电脑上的依赖可在此目录的 PowerShell 运行 `.\BackupRX1.cmd --check`。首次使用请在源码根目录双击 `Build.cmd` 准备运行环境。驱动与运行库请参阅 [USB 帮助](docs/use.md#usb)。修改程序后的离线测试命令如下。

```powershell
python -B tools/test_backup_rx1.py
python -B tools/test_unpack.py
python -B -m unittest discover -s wheel
```

**实机结果**　产品代码 0080812147、固件 1.00 的机身已读回 99,614,720 字节，返回海量存储模式后完成 TPZL 解码和 ext2 扫描。17 项中提取到全部 16 个共享库。该分区未找到 `key_config.bin`，因此显示 16/17、退出码 2。保留这份镜像即可，无需因这一项重复读机。

**旧版提示**　若 0.01.00 显示 `ABORT: expected a DSC-RX1, product 0080812110.`，请使用当前目录的 0.01.01。此版本也修复了在 1,015,808 字节处中断的 USB 传输问题。备份使用独立机型检查，背盘加载器的适用范围保持原样。
