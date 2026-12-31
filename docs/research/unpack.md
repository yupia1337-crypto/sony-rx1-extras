# 一键提取 RX1 研究文件

[English](unpack.en.md) · [研究手册](README.md) · [功能映射](mapping.md)

在 **备份与解包** 中选 **备份并解包** 从相机读取，或选 **打开镜像**、**打开文件夹** 处理本地文件。点 **查看结果文件夹** 查看本次输出。 [图文步骤](../use.md)

实机备份脚本在产品代码 `0080812147`、固件 1.00 的初代 RX1 上读回 95 MiB。1.01.00 桌面程序离线打开同一份镜像，提取到全部 16 个共享库。`key_config.bin` 在该分区中未找到。 [实机验证](../field-notes.md)

界面结果在 `%LOCALAPPDATA%\sony-rx1-extras\research-output`。源码中的 `BackupRX1.cmd` 和 `Unpack.cmd` 写入项目内的 `research-output`。

| 输入 | 怎么辨认 | 当前验证范围 |
| --- | --- | --- |
| 文件系统目录 | 已经解开的目录，文件可以放在任意嵌套子目录 | 机身采集目录实测 17/17 |
| ZIP 或 TAR | 普通归档；TAR 支持 gzip、bz2、xz | 合成归档测试 17/17 |
| 应用分区备份 | TPZL · `/dev/nflasha8` · 95 MiB · 946 条目 | `0080812147` · 16/17 · 缺少 `key_config.bin` |
| 已解码的 ext2 镜像 | 文件偏移 `0x438` 处是 `53 EF`（ext2 超级块魔数） | 合成 ext2（嵌套目录、16,468,000 字节大文件、间接块）通过 |

Sony 零售升级程序、整片 NAND 和上述四类以外的容器会被拒绝，退出码为 1，并说明未识别原因。官方开源包 `linux-kernel.tar.gz` 只有内核源码，实测 0/17。

## Windows 图形界面和命令行

便携版打开 RX1.exe，选择「备份与解包」。系统盘预留 336 MiB。初代 DSC-RX1 固件 1.00，产品代码 0080812110 或 0080812147，选择海量存储器后接线。备份时请保持连接，读回后自动解包。已有镜像的用户可以直接离线解包。

### 从源码运行

若需要从机身备份，先运行 `Build.cmd`，再双击 `BackupRX1.cmd`。下方步骤用于离线文件。

1. [下载项目源码](https://github.com/yupia1337-crypto/sony-rx1-extras/archive/refs/heads/main.zip)并全部解压。`Unpack.cmd` 在源码根目录。已安装 Python 3.10+ 可直接使用，否则先双击一次 [Build.cmd](../build.md) 准备运行环境。
2. 把自己的目录、ZIP/TAR、TPZL 应用分区备份或 ext2 镜像拖到 **Unpack.cmd**。也可以双击后粘贴路径，按回车。路径可以包含空格和中文。
3. 打开 `research-output/rx1-…/report.json` 查看清单。每次生成新目录，提取出的 17 项平铺保存，输入文件保持不变。先看 `libObj.so`，再对照 `viewUnified4.so` 阅读 [E1](experiments.md#e1)。

输入可以放在 `firmware-input/`，它和 `research-output/` 都已由 Git 忽略。源码 ZIP 和研究输入分开放，避免把整个源码包当成输入。

```console
python -B tools/unpack.py "D:\RX1\nflasha8"
python -B tools/unpack.py "D:\RX1\rootfs.tar.gz"
python -B tools/test_unpack.py
```

第一条命令处理 TPZL 应用分区备份，第二条处理归档，替换为实际路径即可。第三条运行全部离线测试，使用合成目录、归档、ext2 和 TPZL 样本，不需要相机或真实分区。

## 报告与异常处理

`report.json` 为 17 项文件各保留一条记录：

- 成功时包含 `status: "ok"`、`bytes`、输入格式 `input`、来源路径 `source` 和用途 `purpose`。来源路径来自目录、归档或镜像内部，只用于记录，不会决定输出位置。
- 同名文件出现在多个位置时，`status` 为 `duplicate / 同名冲突`，`sources` 列出全部冲突来源，这些副本全部跳过。
- 缺失项给出 `detail`；格式不符的库会标记 `expected ARM ELF32 / 库格式不符`，并保留来源路径。
- 工具检查 16 个库的 32 位小端 ARM ELF 共享对象头，按键文件按名称和大小筛选。17 项提取总量上限为 64 MiB，输入分区本身可以更大（J1 为 95 MiB）。

退出码：`0` 表示 17 项齐全，`2` 表示部分或全部缺失，`1` 表示输入或读取失败。以下情况会以退出码 1 给出具体原因，不会生成误导性的完整结果：

- TPZL 头不完整、条目表被截断、条目偏移或长度越界、LZ77 回溯越界、不支持的 TPZL 布局；
- ext2 超级块魔数错误、镜像被截断、inode 表或数据块指针越界、目录项损坏；
- 未知容器，或 ZIP/TAR 读取失败。

## 文件与研究用途

| 文件 | 内容与用途 |
| --- | --- |
| `libObj.so` | 静照输入分派、背盘映射、ISO 步进与设置请求，建议先看 |
| `key_config.bin` | 原始按键与转轮索引，用来核对输入来源 |
| `viewUnified4.so` | ISO 选择页、快速导览、对焦区域，与普通取景作对照 |
| `viewUnified6.so` | 初始设置、设置复位和介质管理页面 |
| `viewUnified7.so` | 保存拍摄参数到记忆位 1/2/3 的界面 |
| `viewUnified2.so` | 补查两个代码段中的相机模型查询 |
| `viewUnified3.so` | 复核界面对模型的查询 |
| `viewUnified5.so` | 核对界面向其他模块同步发送消息的调用 |
| `viewUnified8.so` | 界面模块覆盖对照 |
| `libMWF.so` | 相机对象消息编号、异步调用和数组长度 |
| `libSysDef.so` | 与 `libMWF.so` 对照对象名称和类别 |
| `libInfraCameraProfile.so` | 配置文件扫描与完成通知，核对是否触发导入 |
| `libbackup.so` | 核对设置读写接口与备份调用 |
| `libBizFw.so` | 框架消息等待调用与接收任务排查 |
| `libosal_uipc.so` | 进程间消息队列和回调登记接口 |
| `libosal_utm.so` | 线程创建和子系统编号 |
| `dataflowInfraFramework.so` | 数据流消息转交，区分正文复制和配置解析 |

## 拿到应用分区后继续查什么

产品代码 0080812147 的应用分区包含 447 个普通文件。原厂按键配置由设置服务提供。离线回放原厂读取函数时，使用此前单独采集的 `key_config.bin` 复现了 461 条按键记录。无需为了这个缺项重复备份分区。

[日版 J1 机主的记录](https://github.com/huchenz1/sony-rx1-ram-unlock/issues/1#issuecomment-8209117755) 提到 `/bin/im.elf` 中的影像固件路径。0080812147 的镜像也在这里发现了引用，分区内没有独立的 `av-cam.bin`。文件所在的物理分区仍待确认。

拿到自己的备份后，把报告里的 `source` 与实际文件对应起来，再按[功能映射](mapping.md)、[实验记录](experiments.md)和[待解决问题](questions.md)继续研究。

## 实现与扩展入口

- `tools/unpack.py`：输入识别、统一提取规则、`NAMES` 清单、`PURPOSE` 用途说明和 `report.json` 生成。增加研究文件时，在 `NAMES` 和 `PURPOSE` 中加入条目。
- `tools/rx1_image.py`：独立的 TPZL 解码和 ext2 只读扫描模块，只依赖 Python 标准库，源码 ZIP 不含 `deps/` 也能直接运行。TPZL 解码和 ext2 inode/间接块读取思路来自 [huchenz1/sony-rx1-ram-unlock](https://github.com/huchenz1/sony-rx1-ram-unlock) 的 `decode_tpzl_image`、`inflate_lz77_4k` 和 `ext2_locate_file`（MIT 许可），本仓库增加了边界校验、明确的错误类型、全目录遍历和嵌套目录支持。
- `tools/test_unpack.py`：合成目录、ZIP、TAR、ext2 和 TPZL 测试，以及全新源码目录的独立运行检查。修改输入格式或提取规则后运行 `python -B tools/test_unpack.py`。

机身采集目录为 17/17，该目录另有一份此前采集的按键配置。单独的应用分区镜像为 16/17，官方 Linux 内核源码归档为 0/17。
