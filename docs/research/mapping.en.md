# Function map

[中文](mapping.md) · [Research home](README.en.md) · [Experiments](experiments.en.md) · [Open questions](questions.en.md)

<a id="m1"></a>

## M1 · Inputs and actions in still live view

On the original RX1 sample, follow the input event into the view’s local event and then the action. All codes below are hexadecimal. Read each pair in the same order across the row.

| Input or control | Raw event | Local event | Native action or role |
| --- | --- | --- | --- |
| `KEY_OTHER_WHEEL2` · Rear wheel | `1507003A / 1507003B` | `0F / 0E` | `17 / 16` · Original path returns with wheel compensation off |
| `KEY_OTHER_WHEEL` · Top dial | `1507004A / 1507004B` | `30 / 2F` | `4B / 4A` · Shutter in simulated M with EXP and AEL released |
| `KEY_OTHER_RING` · Aperture ring | `150700DA / 150700DB` | `55 / 54` | `94` · Type 5 |
| Exposure compensation dial | `15060030` | — | Separate input |
| `KEY_TACT_ISO` | `15010152` | `1B` | `22` · Press event in the shared table, physical button unconfirmed |
| `KEY_REMOTE_ISO_PLUS` | `150800A2` | `6A` | `B7` · Next item |
| `KEY_REMOTE_ISO_MINUS` | `15080092` | `74` | `BF` · Previous item |

**The two active conversions** are defined in [`TRIAL`](../../wheel/rx1_wheel.py) and apply to group 1. Group 2 stays intact.

```text
3A → 150800A2 → 6A → B7 → +1
3B → 15080092 → 74 → BF → −1
```

Of nine replayed states in `view/STLREC`, only state 0 dispatched `6A/74` to these actions. The owner observed rear-wheel ISO and top-dial shutter control in M. Plus and minus describe ISO changes. Clockwise direction and events per detent still need a labeled trace.

### Control with the native ISO picker open

The 33-entry picker in `viewUnified4.so` handles rotation separately from the 45-entry live-view step table. These are the 12 arguments observed at `WrapperIso::setIso` during picker replay. Reset to the first column before each input.

| Starting ISO | 3A | 3B | 4A | 4B |
| --- | --- | --- | --- | --- |
| 400 | 500 | 320 | 800 | 200 |
| 500 | 640 | 400 | 800 | 400 |
| 640 | 800 | 500 | 800 | 400 |

Start at 400 to distinguish both dials in either direction. A step down from 500 or up from 640 gives the same result on both.

<a id="m2"></a>

## M2 · The 45-entry step table and AUTO protection

The original order is `0…44`. The public loader’s [`ORDER`](../../wheel/rx1_all_modes.py) is `30, 1…29, 0, 31, 32, 44, 33…43` with zero-based IDs. Each ID selects an item, whose ISO value is listed separately.

| ID | Meaning |
| --- | --- |
| 0 | Ordinary AUTO |
| 1–28 | Fixed ISO 50–25600, in the order of [`FIXED_ISOS`](../../wheel/iso_step.py) |
| 32 | Multi-frame AUTO |
| 33–43 | Multi-frame fixed values |
| 29, 30, 31, 44 | Rejected by the native settings check in the type 5 sample |

In replay, landing on a rejected item produced no ISO settings request. If a view filters out those items first, recheck its actual neighbors.

| Start | Previous ID | Next ID |
| --- | --- | --- |
| 0 · AUTO | 29 × | 31 × |
| 1 · ISO 50 | 30 × | 2 · ISO 64 |
| 28 · ISO 25600 | 27 · ISO 20000 | 29 × |
| 32 · Multi-frame AUTO | 31 × | 44 × |
| 33 · Multi-frame minimum | 44 × | 34 |
| 43 · Multi-frame maximum | 42 | 30 × (wrap) |

× marks a rejection in native replay. The public `test_order` checks the permutation and neighbors. [E2](experiments.en.md#e2) covers native rejection behavior.

**Recovery order** — Apply the ID changes at row indices 0, 30 and 33–44 before the input conversions. Fourteen 4-byte IDs plus a single 16-byte pair block make 15 regions and 72 bytes. Restore the input block first, then the original order. See [`REGIONS`, `inspect`, `restore`](../../wheel/rx1_all_modes.py) and the [recovery notes](../field-notes.en.md).

<a id="m3"></a>

## M3 · Creative Styles, scenes and global settings

These mappings come from saved settings and readbacks on one camera. The menus can retain their original names. The Windows wheel tool handles M1 and M2 only. Color is a separate research track.

| Camera entry | Saved target |
| --- | --- |
| P/A/S/M → Creative Style → Portrait | Classic Negative |
| SCN → Portrait | Classic Chrome (previously GR Negative) |
| Deep | GR Positive V2 |
| Sunset / Autumn Leaves / Light | FL V2 / FL2 V2 / FL3 V2 |
| Vivid / Neutral / Clear | VV2 / IN / SH (all V2) |
| Auto white balance / magenta shift | Pro Warm / M2 |
| High-ISO color retention / grain / global 3D LUT | Vivid / Film / Modern V2 |

On 2026-12-30, after changing SCN Portrait and restoring Deep, all 15 settings groups matched the target at save and reconnect. This count is independent of the 15 wheel regions. A temporary RGB swap read back in both Creative Style Portrait copies, with little visible change in live view or playback. The same test in Deep produced a strong red shift. [Q4](questions.en.md#q4) covers battery retention, which Portrait parameters are used and final JPEG comparisons.

See the [public color experiments](../../color/README.md). Y39 has separate SCN and P/A/S/M trials. The red-isolation trial looked too green and was reverted. The 33³ Club Flash LUT is for desktop editing.
