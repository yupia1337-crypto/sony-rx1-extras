# 色彩实验 · Color experiments

## English

Load [YUPIA CLUB FLASH 0.03.00](YUPIA-Club-RX1-0.03.00.cube) in a Photoshop Color Lookup adjustment layer or another editor that accepts 33³ LUTs. Start with an sRGB JPEG shot in the RX1 Standard style. The LUT changes tone and color. It omits grain and spatial effects. Avoid stacking it with the original preset.

| Experimental profile | Result |
| --- | --- |
| [Yangtao Y39 · Deep](yangtao-deep-0.02.00.json) | The prototype read back the expected values. The visual match still needs checking. |
| [Yangtao Y39 · SCN Portrait](yangtao-scn-0.03.00.json) | The owner saw little or no change with the 3 × 5 × 9 × 9 table. The trial was undone. |
| [Yangtao Y39 · Creative Style Portrait](yangtao-pasm-0.04.00.json) | Separate P/A/S/M profile tested offline. |
| [Club Flash camera candidate](club-flash-0.01.00.json) | Still-photo matrix and daylight parameters only. No camera slot assigned. |
| [Red isolation](real-red-0.01.00.json) | The trial looked too green and was undone. |

Use these JSON profiles for offline inspection only. Keep them off the camera card. The wheel loader leaves color settings alone.

## 可直接用于照片的 LUT

[YUPIA CLUB FLASH 0.03.00](YUPIA-Club-RX1-0.03.00.cube) 面向 RX1「标准」风格的 sRGB JPEG。在 Photoshop「颜色查找」调整图层加载此文件。它只处理颜色和明暗。不要叠加完整的原预设。

## 配方数据

| 文件 | 用途和结果 |
| --- | --- |
| [Y39 深色](yangtao-deep-0.02.00.json) | 原型在深色位置读回成功，成片匹配程度待核验 |
| [Y39 SCN 人像](yangtao-scn-0.03.00.json) | 3 × 5 × 9 × 9 修正表，原型机主反馈变化很小或没有，已撤回 |
| [Y39 普通肖像](yangtao-pasm-0.04.00.json) | P/A/S/M 独立配方，离线验证 |
| [机内直闪候选](club-flash-0.01.00.json) | 仅拟合静照矩阵和日光参数，未指定机内位置 |
| [留红试验](real-red-0.01.00.json) | 机主反馈偏绿，试拍未通过，已撤回 |

## Offline adapter · 离线适配器

After the optional `setup.ps1` developer setup, run the following command from the project root to build a Creative Style Portrait profile object without connecting a camera. SCN Portrait uses a different format.

运行 `setup.ps1` 准备开发环境后，在项目根目录使用以下命令构造上游普通肖像配方对象。此示例不连接相机。

```powershell
.\.venv\Scripts\python.exe -B -c "import rx1; from color import pasm_profile as p; _,_,u=rx1.dependencies(); print(p.make_spec(u.COLOR_SLOTS['portrait'],u.ColorPresetSpec).key)"
```
