# Open questions and report template

[中文](questions.md) · [Research home](README.en.md) · [Function map](mapping.en.md) · [Experiments](experiments.en.md)

With the source alone, check ordering in [E2](experiments.en.md#e2). With an original RX1, start with a short observation from Q2 or Q3. Vary one condition at a time and record stock behavior as a control. Follow the [illustrated guide](../use.en.md) for connection and recovery.

<a id="q1"></a>

## Q1 · Top priority · Can both tables return after a battery swap?

An ordinary restart retained the feature once. A battery swap was reported to clear it. Find the first step where behavior changes. Run restart and battery removal as separate trials, each starting with a working shortcut.

| Stage | Action | Record |
| --- | --- | --- |
| A | In A live view, step once each way from 400, resetting the start each time. Repeat from AUTO. | Expect 500 and 320 across the two directions. AUTO should hold both ways. Label physical direction. |
| B | Disconnect USB. In trial one, power off and on normally. In trial two, power off, wait for the access lamp to go out, remove and reinsert the battery, then power on. | Power-off interval, mode dial and first live-view state |
| C | Before reconnecting, repeat A and check the top dial in M, playback and existing color settings. | Record fixed ISO, AUTO and other controls separately |
| D | Reconnect to the original PC last. Choose Detect camera. Record the result before any reload. | App status, differences across reconnect and any external reload |

**Completion criteria** — Two consecutive battery swaps with no external reload, fixed ISO working both ways, AUTO protected, shutter, playback and existing colors intact, and a working return to stock. If AUTO jumps to 50, record that failure separately and follow [recovery](../field-notes.en.md) to end the trial.

**Offline research** — Start at [E4](experiments.en.md#e4). Prioritize evidence of how the native receiver interprets settings and when startup applies them. With observations that differ by one native setting, repeat A → B → A and compare both tables before and after initialization. Keep the mapping-only counterexample in the comparison.

**Regression tests** — In [test_all_modes.py](../../wheel/test_all_modes.py) compare external reload with `test_reapply_after_camera_reset`, interrupted recovery with `test_each_cut` and `test_restore_after_every_interruption`, and unrelated changes with `test_foreign_changes`. A new startup test should cover the period before any loader call.

<a id="q2"></a>

## Q2 · Can a foreground view change ISO unintentionally?

Start with the six pass-through states in [E3](experiments.en.md#e3). In stock and enabled configurations, start at A and ISO 400. Open Fn, Quick Navi, the movable focus frame and the ISO help screen in separate trials. Turn one click. Record cursor movement, ISO after exit and any popup. State numbers are internal labels. Describe what was visible on screen.

If rotation changes ISO when it should move the focus frame, give the shortest sequence and the stock result. Record half-press, active focus, video, playback zoom and rapid rotation separately.

<a id="q3"></a>

## Q3 · Does the published GUI reproduce the prototype on camera?

Follow the [user guide](../use.en.md) through detection, activation, shooting and restoration. Start with A and 400 → 500 → 400. Record physical direction and displayed ISO at each click and check EXIF ISO in the original photos. Repeat the same sequence after restoration.

Then check P/S/M, an outward step at 50 and 25600, multi-frame AUTO and both multi-frame endpoints. For existing MR1/2/3 still presets, record the recalled exposure mode. Mark unavailable cases as skipped. Check AUTO in the menu. EXIF gives the ISO selected for that exposure.

<a id="q4"></a>

## Q4 · Which color settings does each Portrait entry use?

On a body with the [M3](mapping.en.md#m3) settings, fix the framing and lighting. Include skin tones, red and green objects and a gray card. Shoot Standard, Creative Style Portrait and Deep, then shoot SCN Portrait separately. Hold white balance, exposure and style parameters constant where possible. Note anything SCN takes over. Compare mode, available style metadata and visible differences in the original JPEGs.

Report readback after save, readback after battery removal and JPEG appearance in separate fields. Leave the image result open if only the first two were checked.

<a id="report"></a>

## Copy this template

Post battery observations to [Issue #1](https://github.com/yupia1337-crypto/sony-rx1-extras/issues/1). For other work see [Contributing](../../CONTRIBUTING.md). Share the steps and values needed for reproduction. Omit serial numbers, personal paths, original backups and photos.

```text
Question ID and result (pass / fail / skipped / open)
Evidence (camera / native offline replay / public simulation)
Model, firmware, software version and environment
Start (mode, screen, ISO, stock or enabled)
Steps and direction of each click
Stock control / expected / observed
Displayed ISO / menu AUTO / fixed EXIF ISO
Power-off, battery swap and reconnect results / any external reload
Shutter, playback, color and restoration outcome
Reproductions / attempts
Relevant files, test names or missing evidence
```
