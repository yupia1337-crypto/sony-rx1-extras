# 色彩实验 · Color experiments

## 可直接用于照片的 LUT

[YUPIA CLUB FLASH 0.03.00](YUPIA-Club-RX1-0.03.00.cube) 面向 RX1「标准」风格的 sRGB JPEG。在 Photoshop「颜色查找」调整图层加载此文件。它只处理颜色和明暗。不要叠加完整的原预设。

Use the 33³ desktop LUT on a Standard-style sRGB JPEG in a compatible editor. Grain and spatial effects are outside its scope.

## 配方数据

| 文件 | 用途和结果 |
| --- | --- |
| [Y39 深色](yangtao-deep-0.02.00.json) | 原型在深色位置读回成功，成片匹配程度待核验 |
| [Y39 SCN 人像](yangtao-scn-0.03.00.json) | 3 × 5 × 9 × 9 修正表，原型机主反馈变化很小或没有，已撤回 |
| [Y39 普通肖像](yangtao-pasm-0.04.00.json) | P/A/S/M 独立配方，离线验证 |
| [机内直闪候选](club-flash-0.01.00.json) | 仅拟合静照矩阵和日光参数，未指定机内位置 |
| [留红试验](real-red-0.01.00.json) | 机主反馈偏绿，试拍未通过，已撤回 |

JSON files are experimental data for offline inspection. Keep them off the camera card. The wheel loader never installs colors. The SCN Portrait and P/A/S/M Creative Style Portrait profiles use different structures.

安装项目依赖后，在项目根目录使用以下命令构造上游普通肖像配方对象。此示例不连接相机。

```powershell
.\.venv\Scripts\python.exe -B -c "import rx1; from color import pasm_profile as p; _,_,u=rx1.dependencies(); print(p.make_spec(u.COLOR_SLOTS['portrait'],u.ColorPresetSpec).key)"
```
