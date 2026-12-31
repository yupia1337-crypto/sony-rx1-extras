# Research log and controlled experiments

[中文](experiments.md) · [Research home](README.en.md) · [Function map](mapping.en.md) · [Open questions](questions.en.md)

E1–E4 summarize offline work on a sample from the original RX1. E5 separates owner observations, readbacks and public app checks. Counts refer to actions, transfers, instances or refreshes as indicated.

<a id="e1"></a>

## E1 · Finding the single-step action

1. Replay 3A, 3B, 4A and 4B separately in each layout group, in still view with EXP and AEL released. Compare the local events and actions in [M1](mapping.en.md#m1). Repeat in the ISO picker from 400, 500 and 640.
2. The picker has a model override. In the input order above, the generic table returns decimal 12, 11, 6, 5. This configuration returns 6, 5, 12, 11. Fixed values use IDs 2–29 in the picker and 1–28 in live view. Using the generic table here would swap the roles of the dials.
3. Trace 1,904 candidate inputs. Only the remote ISO plus and minus press events reached the intended still actions. Across eight conversion tables, 15,232 conversions showed no other input becoming either event. Group 1 therefore routes the rear wheel to the existing ISO actions, preserving native stepping and the top dial.
4. After observing a request, check submission, display and image separately. An action could return 0 even when simulated submission failed. Record the return value separately.

<a id="e2"></a>

## E2 · Why recovery needs both tables

Replay 3A, 3B, 4A and 4B in four initial states across P/A/S/M and MR1/2/3 for 4 × 7 × 4 = 112 input paths. Memory positions use simulated still settings. When the rear wheel reaches an ISO action, check both directions from fixed 400, ordinary AUTO and multi-frame AUTO separately.

| Wheel mapping | Order | 400 +1 | 400 −1 | AUTO +1 |
| --- | --- | --- | --- | --- |
| Stock | Stock | — | — | — |
| Direct | Stock | 500 | 320 | **50** |
| Stock | Protected | — | — | — |
| Direct | Protected | 500 | 320 | — |

A dash means no ISO request. The original mapping still takes the original action. With only the mapping applied, stepping up from multi-frame AUTO also requests a fixed value. Testing only ISO 400 would miss both failures.

- **Full boundary replay** · Two AUTO modes, 28 ordinary fixed and 11 multi-frame fixed settings gave 41 starts × two directions × seven modes = 574 actions. With protected ordering, neither AUTO requested a fixed value, and outward steps at fixed endpoints produced no submission. Six additional cases covered failed reads, disabled settings or failed availability checks.
- **AUTO limits control** · Across 1,624 actions and 609 memory transfers, entries 10, 108 and 109 carried ISO, upper limit and lower limit. With stock order and an AUTO range of 400–1600, AUTO +1 still requested 50 and 400 −1 still requested 320.
- **Public check** · Run the [three commands](README.en.md). `test_order` checks adjacency. `test_reapply_after_camera_reset` checks external reapplication after a reset. See [Q1](questions.en.md#q1) for automatic recovery.

<a id="e3"></a>

## E3 · Which screens can pass rotation down to live view?

Replay 34 foreground states × four inputs × three configurations (stock group 1, trial group 1, stock group 2) using the 0.04.00 mapping. **12 of 408 dispatches reached a lower ISO event** when still state 0 in group 1 was underneath. Replay stopped at dispatch. The simulator supplied the view stack.

| Foreground view | Handled or stopped | Passed down |
| --- | --- | --- |
| Fn | 1, 2 | — |
| Quick Navi | 1, 2 | 3 |
| Focus area | 1, 2 | 3 |
| Focus control | 1, 2 | — |
| Focus magnifier | 1–3 | — |
| ISO picker | 1 | 2 |
| Settings menu | 1–4 | — |
| MovieRecPatch | 1, 4–6 | 2, 3 |
| Caution | 1–7, 10 | 8 |

State numbers belong to each view. Caution 9 had no trigger table and was excluded. Start with the movable focus frame, use Fn as a control and record ISO after leaving each screen.

<a id="e4"></a>

## E4 · Three rounds of battery-retention research

### Round 1 · Identify the settings receiver

Start with settings the owner can save. Nine user-key groups (280 rows) and two wheel groups (five rows) produced 1,140 ordinary property requests in M and three memory positions. None of the 11 properties appeared in the 141 memory conversion pairs checked. The assignable ISO key opens the picker. Wheel exposure compensation has its own memory mapping.

Next, review 16 camera libraries. The UI sends requests to `0x30001` and waits on `0x20002`. Known fixed endpoints did not identify the configuration receiver. Some IDs are allocated at runtime. Image database creation at startup is a separate operation. Normal generation and automatic startup import of `CAMPRO01.DAT` on this model remain unobserved.

### Round 2 · Separate the settings block from ISO parameters

Offsets are zero-based and inclusive. Bytes 356–499 of the 544-byte intermediate record correspond to bytes 414–557 of the 560-byte UI structure.

| Identifier | Sender or reply observation |
| --- | --- |
| `0x40BA` | Load body carries 144 bytes starting at offset 8 |
| `0x40BB` | Generate reply returns a block of that length at offset 12 |
| `0x4032` | Uses five separately supplied ISO arguments |

Use one zero-filled input and 144 inputs with a single byte set to 1. Combine these 145 inputs with AUTO, 320, 400 and 500, and stock or direct tables for 1,160 paired conversions. The sender passed the array unchanged. ISO output followed the separate arguments. A script linked these stages. Receiver interpretation is unknown and no byte has been assigned to the wheel.

### Round 3 · Rebuild the UI and inspect both tables

Use 146 inputs for stock tables and four each for the three other states, giving 158 cases. Rebuild each twice. Query alone produced zero load requests in 158 runs. Explicitly passing the result to initialization produced 158 requests in 158 runs. Across 316 simulated instances and 948 menu refreshes, the pairs and all 45 entries retained their starting state. Zero of the 292 stock instances regained direct ISO.

The observed table states fed the separate E2 action replay. The most useful new evidence would identify a field actually read by the receiver or compare two observations differing in one native setting. Continue at [Q1](questions.en.md#q1).

<a id="e5"></a>

## E5 · Camera and public software timeline

| Version | Observation |
| --- | --- |
| 0.04.00 | Camera prototype in M, 500 → 640 → 500 without a popup, then restored |
| 0.05.00 | Camera prototype, fixed ISO both ways in P/A/S/M, AUTO in A and shutter in M. A reconnect showed 15/15. One restart retained the behavior. A later reconnect showed 0/15. The owner also reported loss after battery removal. Exact reset time unknown. MR skipped for lack of suitable presets. |
| 0.05.01 → 0.06.00 → 1.00.00 | Public loader simulation → 30 portable offline tests → 36 GUI release offline tests. Full on-camera verification of the published GUI remains open. |
| Android 0.04.04 | [OTG survey](../../android/README.md) found five properties on one body. Only read-only battery level matched the 27 standard properties checked. ISO was absent. |

See [version and recovery notes](../field-notes.en.md). The application version and recovery record format are tracked separately.
