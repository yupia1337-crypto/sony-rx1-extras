# 一键提取 RX1 研究文件

[English](unpack.en.md) · [研究手册](README.md) · [功能映射](mapping.md)

**先看手里的文件。** 之前研究用的是从初代 DSC-RX1 机身采集的 16 个库和 1 份按键配置。只要目录、ZIP 或 TAR 里已经包含这些文件，工具就能按名称提取。现有机身目录实测 17/17。官方开源包 `linux-kernel.tar.gz` 只有内核源码，实测 0/17。

手头只有 Sony 升级程序、专有固件容器或裸分区镜像时，需要先取得展开的文件系统。当前没有初代升级包样本验证这一步。没有机身文件也能做[五分钟离线实验](README.md)。

## Windows 操作

1. [下载项目源码](https://github.com/yupia1337-crypto/sony-rx1-extras/archive/refs/heads/main.zip)并全部解压。`Unpack.cmd` 在源码根目录。已安装 Python 3.10+ 可直接用，否则先双击一次 [Build.cmd](../build.md) 准备运行环境。
2. 把自己的文件系统目录或一个压缩包拖到 **Unpack.cmd**。也可以双击后粘贴输入路径，按回车。源码 ZIP 和研究输入分开放。
3. 在 `research-output/rx1-…/` 打开 `report.json`。每次生成新目录，文件平铺，原件保留。先找 `libObj.so`，再对照 `viewUnified4.so` 阅读 [E1](experiments.md#e1)。

```console
python -B tools/unpack.py "D:\RX1\rootfs.tar.gz"
python -B tools/test_unpack.py
```

第一条是跨平台命令，替换为实际路径。第二条用合成样本测试。支持普通 TAR 和 gzip、bz2、xz 压缩的 TAR。只扫描一层归档及其中的目录，嵌套压缩包请单独提供。

## 文件与研究用途

| 文件 | 之前用它查什么 |
| --- | --- |
| `libObj.so` | 静照输入分派、背盘映射、ISO 步进与设置请求，建议先看 |
| `key_config.bin` | 原始按键与转轮索引，用来核对输入来源 |
| `viewUnified4.so` | ISO 选择页、快速导览、对焦区域，与普通取景作对照 |
| `viewUnified6.so` | 初始设置、设置复位和介质管理页面 |
| `viewUnified7.so` | 保存拍摄参数到记忆位 1/2/3 的界面 |
| `viewUnified2.so` | 补查两个代码段中的相机模型查询，曾漏掉 11 处 |
| `viewUnified3.so` | 复核界面对模型的查询，记录到 1 处候选 |
| `viewUnified5.so` | 核对界面向其他模块同步发送消息的 3 处调用 |
| `viewUnified8.so` | 界面模块覆盖对照，本轮未识别到目标模型查询 |
| `libMWF.so` | 相机对象消息编号、异步调用和数组长度 |
| `libSysDef.so` | 与 libMWF 对照对象名称和类别 |
| `libInfraCameraProfile.so` | 配置文件扫描与完成通知，核对是否触发导入 |
| `libbackup.so` | 核对设置读写接口与备份调用 |
| `libBizFw.so` | 框架消息等待调用与接收任务排查 |
| `libosal_uipc.so` | 进程间消息队列和回调登记接口 |
| `libosal_utm.so` | 线程创建和子系统编号 |
| `dataflowInfraFramework.so` | 数据流消息转交，区分正文复制和配置解析 |

## 怎么看报告

退出码 0 表示 17 项齐全，2 表示部分或全部缺失，1 表示输入或读取失败。`missing` 时检查是否选对文件系统，`duplicate` 时选更具体的单一版本目录。同名冲突全部跳过。工具检查库的 32 位小端 ARM ELF 共享对象头，按键文件按名称和大小筛选。总提取上限 64 MiB。机型和版本仍按输入来源确认。

`key_settings.json` 和机身属性来自运行时观察。菜单分支、配置路径清单和回放结果来自后续研究。工具只生成提取报告。输入可放在 `firmware-input/`，它和输出目录都已由 Git 忽略。
