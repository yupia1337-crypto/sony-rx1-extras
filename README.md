# Sony RX1 Extras · 背盘直调 ISO

**初代 DSC-RX1 的背面控制盘可以在取景时直接调 ISO。** 选好固定 ISO 后，转动背面的 DISP 圆盘即可逐档调整。选择 AUTO 后，普通取景中转动背盘应保持 AUTO。右上旋钮保留原来的功能。

[English guide](README.en.md) · [English field notes](docs/field-notes.en.md) · [实测与限制](docs/field-notes.md) · [参与换电保留研究](https://github.com/yupia1337-crypto/sony-rx1-extras/issues/1) · [MIT](LICENSE)

这是 [huchenz1/sony-rx1-ram-unlock](https://github.com/huchenz1/sony-rx1-ram-unlock) 的独立配套扩展，由 [yupia1337-crypto](https://github.com/yupia1337-crypto) 维护。加载器调用原项目的机型检查和地址转换接口，以及 [ma1co/Sony-PMCA-RE](https://github.com/ma1co/Sony-PMCA-RE) 的相机通信接口。背盘调节、AUTO 保护、单独撤回和测试由本项目提供。无需先加载其他解锁功能。

> **兼容范围**　Windows，初代 DSC-RX1，固件 1.00，产品代码 `0080812110`。其他版本会中止。原型在一台初代 RX1 上完成了部分实拍操作，公开版 0.05.01 已通过离线测试，尚待独立真机复验。
>
> **临时生效**　加载时仅修改运行内存。换电后需重新加载。操作会切换 USB 工作模式，请使用充足电量和可靠的数据线，关闭占用相机的软件，等待相机恢复大容量存储再拔线。请勿混用其他修改背盘或 ISO 菜单的工具。

## 先看模拟效果

有 Python 3.10+ 即可，在解压后的项目根目录运行。此命令不会访问 USB。

```powershell
python -B wheel/demo.py
```

模拟器依次显示 `Original → Active → Original`，并演示 `400 → 500`、`500 → 640` 和 `AUTO → AUTO`。

## 在相机上使用

### 1. 准备电脑

[下载源码 ZIP](https://github.com/yupia1337-crypto/sony-rx1-extras/archive/refs/heads/main.zip)，解压到本地 NTFS 目录。安装 Python 3.10+ 和 Git。需要与[上游工具](https://github.com/huchenz1/sony-rx1-ram-unlock/blob/main/README_zh.md)兼容的 libusb 环境。安装脚本在本目录创建独立 Python 环境并下载两个公开依赖，不更改 USB 驱动或相机。

```powershell
powershell -NoProfile -File .\setup.ps1
```

### 2. 查看状态并加载

将相机 USB 连接设为「大容量存储」，只连接一台 RX1。先执行以下命令。

```powershell
.\.venv\Scripts\python.exe rx1.py status
```

| 输出 | 下一步 |
| --- | --- |
| `Original` | 可以执行下方的加载命令 |
| `Active` | 已有映射，跳过加载 |
| `Incomplete` | 保留恢复记录，按第 4 步撤回 |
| 机型、固件或布局检查失败 | 停止操作，记录报错并隐去个人信息 |

仅在 `Original` 状态下执行一次。

```powershell
.\.venv\Scripts\python.exe rx1.py apply
```

确认出现 `Active` 和 `Camera returned to USB mass storage.`。等读写灯熄灭，安全弹出并拔线。

### 3. 试拍

1. A 档，按 Fn 选择固定 ISO 400，退出所有菜单。
2. 背盘向一个方向轻转一格，再反转一格，检查 ISO 变化并返回 400。
3. 选择 ISO AUTO，退出菜单，正反各转一格，重新打开 ISO 确认仍为 AUTO。
4. M 档确认右上旋钮仍调快门。遇到异常请停止试拍并撤回。

### 4. 单独撤回

在同一台电脑、同一 Windows 用户下重新连接同一台相机，执行以下命令。

```powershell
.\.venv\Scripts\python.exe rx1.py restore
```

撤回只恢复本项目的背盘映射和 ISO 顺序，保留当前 ISO 值与配色。请保管 `%LOCALAPPDATA%\sony-rx1-extras\pending.json`，无需上传它。连接中断时先查状态。若记录丢失或配置不匹配，请勿伪造记录，先查看[恢复说明](docs/field-notes.md)。

## 征集帮助 · 换电后保留背盘设置

原型曾在普通关机后保留，但取出电池后失效。我们希望在保留 AUTO 保护的同时，让背盘调节跨换电继续工作。欢迎在 [Issue #1](https://github.com/yupia1337-crypto/sony-rx1-extras/issues/1) 分享已有观察和可撤回的方案。没有相机也可以贡献模拟测试。

## 其他工具

- [安卓 OTG 属性检查](android/) · 手机只读查询，独立使用。
- [色彩实验](color/) · YUPIA CLUB FLASH 桌面 LUT、阳桃配方和留红试验记录。
- [开发与验证](CONTRIBUTING.md) · 本地测试命令、项目分工和提交建议。
