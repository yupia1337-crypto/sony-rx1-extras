# 初代 RX1 逆向研究手册

[English](README.en.md) · [功能映射](mapping.md) · [实验记录](experiments.md) · [待解决问题与报告模板](questions.md) · [项目首页](../../README.md)

[备份与解包 · 实机 16/17 及文件用途](unpack.md)

实机备份脚本在产品代码 `0080812147`、固件 1.00 的初代 RX1 上读回 95 MiB。1.01.00 桌面程序离线打开同一份镜像，提取到全部 16 个共享库。`key_config.bin` 在该分区中未找到。

**当前目标是换电后保留背盘直调和 AUTO 保护。** 一台 DSC-RX1 上，0.05.00 原型在 P/A/S/M 能双向调固定 ISO，A 档 AUTO 转一格仍为 AUTO。机主报告换电后直调消失。只保留背盘映射会在离线回放中把 AUTO 调到 ISO 50。接手时先复查下面两个条件。

| 要回答的问题 | 已有证据 | 接着做 |
| --- | --- | --- |
| 背盘为什么能调 ISO？ | [M1 · 输入到动作](mapping.md#m1) | 区分普通取景与 ISO 选择页，从 ISO 400 开始 |
| AUTO 为什么会跳到 50？ | [M2 · 档位顺序](mapping.md#m2) 和 [E2 · 四组对照](experiments.md#e2) | 用下面的命令检查两端和两种 AUTO |
| 在哪一步丢失设置？ | [E4 · 初始化与刷新](experiments.md#e4) 和 [E5 · 实机时间线](experiments.md#e5) | [Q1 · 分开记录重启、换电和重连](questions.md#q1) |
| 菜单里转盘会串到 ISO 吗？ | [E3 · 前台界面](experiments.md#e3) | [Q2 · 先查对焦框和快速导览](questions.md#q2) |
| 哪个肖像入口对应 Classic Chrome？ | [M3 · 配色与设置](mapping.md#m3) | [Q4 · 同场景对照](questions.md#q4) |

## 第一次复查，约五分钟

[下载源码 ZIP](https://github.com/yupia1337-crypto/sony-rx1-extras/archive/refs/heads/main.zip)，全部解压。在含 `Build.cmd` 的目录打开终端，用 Python 3.10 或更新版本运行。只使用标准库和仓库源码，相机保持断开。需要安装工具时看[开发教程](../build.md)。

```console
python -B wheel/demo.py
python -B -m unittest discover -s wheel -p test_all_modes.py -v
python -B -c "from wheel.rx1_all_modes import ORDER as o, IDS; print(len(o), len(IDS)); print([(v,o[o.index(v)-1],o[(o.index(v)+1)%len(o)]) for v in (0,1,28,32,33,43)])"
```

1. 演示用模拟机完成原厂 → 启用 → 原厂，再用数值模型算出 400 → 500、500 → 640、AUTO → AUTO。
2. `1.00.00` 的 [10 个测试](../../wheel/test_all_modes.py)检查顺序、加载、断线、恢复和重复加载。最后应显示 `OK`。
3. 最后一条直接读取加载器的 `ORDER`。第一行是总行数和改变的行数。下一行每组三个数分别是当前 ID、前一项、后一项。

```text
45 14
[(0, 29, 31), (1, 30, 2), (28, 27, 29), (32, 31, 44), (33, 44, 34), (43, 42, 30)]
```

**第一个练习**　在最后一条命令的导入语句后、第一次 `print` 前插入 `o=tuple(range(45))`，只比较第二行。普通 AUTO 的后一项从 31 变成 1，即 ISO 50。`IDS` 仍来自公开加载器。这个练习只改变当前 Python 进程里的列表顺序。

## 读懂证据

- **实机**记录机主操作、画面反馈和工具读回。每项分别注明，机身为初代 DSC-RX1，目标固件 1.00。软件版本见[实测记录](../field-notes.md)。
- **原生离线回放**来自对本机类型 5 的 ARM 界面样本跟踪。研究时固定输入、属性和视图状态，在事件分派、设置请求或初始化转交处读结果。[实验记录](experiments.md)给出条件、对照和观察终点。
- **公开模拟**用 Python 在内存中构造表和故障。上面三条命令可以直接复查公开代码。原生回放需要单独的机身样本和回放环境，仓库提供整理后的观测数据和复查方法。

## 源码入口

从 [原项目 sony-rx1-ram-unlock](https://github.com/huchenz1/sony-rx1-ram-unlock) 和 [Sony-PMCA-RE](https://github.com/ma1co/Sony-PMCA-RE) 了解基础工具。本项目的 [rx1.py](../../rx1.py) 负责相机连接与机型检查，[rx1_wheel.py](../../wheel/rx1_wheel.py) 定义输入对，[rx1_all_modes.py](../../wheel/rx1_all_modes.py) 负责顺序和恢复。[数值参考](../../wheel/iso_step.py)和[早期 C 原型](../../wheel/native/)分别用于计算和离线研究。[tools/unpack.py](../../tools/unpack.py) 和 [tools/rx1_image.py](../../tools/rx1_image.py) 负责离线解包和文件提取，[解包教程](unpack.md) 列出输入格式、报告字段和后续入口。

有新观察时，复制[报告模板](questions.md#report)。换电结果集中到 [Issue #1](https://github.com/yupia1337-crypto/sony-rx1-extras/issues/1)。
