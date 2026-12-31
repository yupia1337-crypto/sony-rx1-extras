# Original DSC-RX1 field notes and software checks

[中文](field-notes.md) · [Setup and use](../README.en.md) · [Battery-swap discussion](https://github.com/yupia1337-crypto/sony-rx1-extras/issues/1)

[Research handbook](https://github.com/yupia1337-crypto/sony-rx1-extras/blob/main/docs/research/README.en.md) · [Battery-swap comparison](https://github.com/yupia1337-crypto/sony-rx1-extras/blob/main/docs/research/questions.en.md#q1)

## 1.01.00 · Camera verification

The backup script read 95 MiB from an original RX1 with product code `0080812147` and firmware 1.00. The 1.01.00 desktop workflow reopened that image offline and extracted all 16 libraries. The partition lacked `key_config.bin`.

| Step | Observed result |
| --- | --- |
| On camera | BackupRX1.cmd 0.01.01 checked the body and firmware, read the application partition and returned to Mass Storage |
| Raw image | `application.img` · 99,614,720 bytes, 946 TPZL entries |
| ext2 | 61,997,056 bytes, 18 directories, 447 regular files |
| Desktop | 25 wheel states, 8 archive states and 7 dialogs in each language. An off-screen desktop test ran the portable extraction workflow on the camera image and produced a report |

The first attempt exposed the old 0080812110 restriction. Backup now checks product codes separately. A fix for interrupted USB transfers allowed the full 95 MiB read. Wheel loading still requires 0080812110. A live backup initiated from the graphical interface remains to be tested.

[Illustrated guide](use.en.md) · [What the files do](https://github.com/yupia1337-crypto/sony-rx1-extras/blob/main/docs/research/unpack.en.md)

## Wheel verification

| Version | Observed | Still open |
| --- | --- | --- |
| 0.04.00 prototype | In manual mode, the owner saw ISO 500 → 640 → 500 without a menu opening. The trial was then undone. | Physical direction and an event log for each click. |
| 0.05.00 prototype | On one camera, fixed ISO worked in P/A/S/M. AUTO held in A mode. The top dial still set shutter speed in M. One reconnection confirmed all 15 regions. | Memory positions 1/2/3, multi-frame modes, recording, endpoints and a complete EXIF comparison. |
| 0.05.01 public loader | Simulated status, loading, readback, interrupted transfers and recovery passed. Public dependencies imported successfully. | End-to-end verification of the public loader on a camera. |
| 0.06.00 portable build | Windows build, 30 offline tests, packaged demo and import checks passed. | Loading, shooting and restoring on hardware with this build. |
| 1.00.00 desktop | 25 states and 5 dialogs in each language, startup probe and 36 offline checks | Camera detection, activation, shooting and recovery on hardware |

One ordinary restart retained the mapping. A later check found the original settings again. The exact reset point is unknown. The owner confirmed that removing and reinserting the battery cleared the shortcut.

## Why AUTO needs a separate check

With the wheel mapping alone, an early simulation requested ISO 50 on the first upward step from AUTO. The loader reorders 14 IDs in the 45-entry ISO list before applying two wheel bindings. It preserves the order within each fixed range and leaves the second group of controls alone. The changes occupy 72 bytes in RAM. The loader checks two readback paths and stops on unexpected edits.

## Recovering after an interruption

1. Keep `%LOCALAPPDATA%\sony-rx1-extras\pending.json` private. The loader creates this recovery record before writing. The desktop app uses the 0.05.00 record format.
2. The loader attempts to undo an interrupted change. If the USB connection drops, wait until the camera returns to Mass Storage mode. Reconnect the same body on the same computer and Windows account. Choose [Detect camera](use.en.md).
3. If the wheel is enabled or the app reports an interrupted change, use the matching record and choose [Restore wheel](use.en.md). It removes the wheel bindings first, restores the menu order, checks both groups and all 45 rows, then archives the record.
4. If status is `Original`, no further write is needed. If the record is missing or the state is unknown, stop and keep the error message. Avoid global resets, forced writes and records copied from another camera.
5. When reporting a problem, include the firmware, starting state and steps to reproduce it. Remove identifiers, account names and local paths. Keep backups, original logs and personal images private.
