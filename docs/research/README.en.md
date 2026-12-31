# Reverse engineering the original RX1

[中文](README.md) · [Function map](mapping.en.md) · [Experiments](experiments.en.md) · [Open questions and report template](questions.en.md) · [Home](../../README.en.md)

[Backup and extraction · 16/17 camera result and file descriptions](unpack.en.md)

The backup script read 95 MiB from an original RX1 with product code `0080812147` and firmware 1.00. The 1.01.00 desktop workflow reopened that image offline and extracted all 16 libraries. The partition lacked `key_config.bin`.

**The goal is to keep both rear-wheel ISO and AUTO protection after a battery swap.** On one DSC-RX1, prototype 0.05.00 changed fixed ISO in both directions in P/A/S/M. AUTO held after a single click in A. The owner reported losing the shortcut after removing the battery. In offline replay, restoring the wheel assignment alone made AUTO jump to ISO 50. Start by checking both behaviors.

| Question | Evidence | Next step |
| --- | --- | --- |
| How does the wheel change ISO? | [M1 · Input and actions](mapping.en.md#m1) | Separate live view from the ISO picker. Start at ISO 400. |
| Why can AUTO jump to 50? | [M2 · Ordering](mapping.en.md#m2) and [E2 · Four controls](experiments.en.md#e2) | Check both endpoints and both AUTO modes below |
| When does the shortcut disappear? | [E4 · Initialization and refresh](experiments.en.md#e4) and [E5 · Camera timeline](experiments.en.md#e5) | [Q1 · Separate restart, battery swap and reconnect](questions.en.md#q1) |
| Can a foreground screen pass rotation to ISO? | [E3 · Foreground views](experiments.en.md#e3) | [Q2 · Start with focus area and Quick Navi](questions.en.md#q2) |
| Which Portrait entry maps to Classic Chrome? | [M3 · Color and settings](mapping.en.md#m3) | [Q4 · Compare a fixed scene](questions.en.md#q4) |

## A five-minute first check

[Download the source ZIP](https://github.com/yupia1337-crypto/sony-rx1-extras/archive/refs/heads/main.zip) and extract it. Open a terminal in the folder containing `Build.cmd`. Use Python 3.10 or later. These commands need only the standard library and the source tree. Leave the camera disconnected. See the [developer guide](../build.en.md) for setup.

```console
python -B wheel/demo.py
python -B -m unittest discover -s wheel -p test_all_modes.py -v
python -B -c "from wheel.rx1_all_modes import ORDER as o, IDS; print(len(o), len(IDS)); print([(v,o[o.index(v)-1],o[(o.index(v)+1)%len(o)]) for v in (0,1,28,32,33,43)])"
```

1. The demo takes a simulated camera from original to active and back. The numerical model then prints 400 → 500, 500 → 640 and AUTO → AUTO.
2. The [10 tests](../../wheel/test_all_modes.py) in `1.00.00` cover ordering, application, disconnection, recovery and reapplication. Look for `OK`.
3. The last command reads the loader’s `ORDER` directly. The first line gives the total and changed row counts. Each tuple gives the current ID, previous ID and next ID.

```text
45 14
[(0, 29, 31), (1, 30, 2), (28, 27, 29), (32, 31, 44), (33, 44, 34), (43, 42, 30)]
```

**First exercise** — Insert `o=tuple(range(45))` after the import and before the first `print` in the last command. Compare just the second line. The next ID after ordinary AUTO changes from 31 to 1, which means ISO 50. `IDS` still comes from the public loader. This exercise changes the order only inside the current Python process.

## Reading the evidence

- **On camera** covers the owner’s observations and tool readbacks, labeled separately. The target is the original DSC-RX1 with firmware 1.00. See the [field notes](../field-notes.en.md) for software versions.
- **Native offline replay** traces a type 5 ARM UI sample with controlled inputs, properties and view states. Observations stop at dispatch, a settings request or an initialization handoff. The [experiments](experiments.en.md) list controls and endpoints.
- **Public simulation** uses Python tables and injected failures in memory. The three commands above exercise the public code. Native replay requires a separate camera sample and replay environment. This repository documents the resulting observations and how to check them.

## Where to read the code

The [upstream project](https://github.com/huchenz1/sony-rx1-ram-unlock) and [Sony-PMCA-RE](https://github.com/ma1co/Sony-PMCA-RE) provide background on the tools. In this project, [rx1.py](../../rx1.py) handles the camera connection and model check, [rx1_wheel.py](../../wheel/rx1_wheel.py) defines input pairs and [rx1_all_modes.py](../../wheel/rx1_all_modes.py) manages ordering and recovery. The [numerical reference](../../wheel/iso_step.py) and [early C prototypes](../../wheel/native/) support separate offline work. [tools/unpack.py](../../tools/unpack.py) and [tools/rx1_image.py](../../tools/rx1_image.py) handle offline unpacking and file extraction; the [unpack guide](unpack.en.md) lists input formats, report fields and next steps.

Copy the [report template](questions.en.md#report) for new observations. Battery-swap results go in [Issue #1](https://github.com/yupia1337-crypto/sony-rx1-extras/issues/1).
