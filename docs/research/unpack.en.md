# Extract RX1 research files

[中文](unpack.md) · [Research handbook](README.en.md) · [Function map](mapping.en.md)

In **Backup & Extract**, choose **Back up & extract** for a camera or **Open image** or **Open folder** for local inputs. Choose **Show results** for the current run. [Illustrated steps](../use.en.md)

The backup script read 95 MiB from an original RX1 with product code `0080812147` and firmware 1.00. The 1.01.00 desktop workflow reopened that image offline and extracted all 16 libraries. The partition lacked `key_config.bin`. [Camera verification](../field-notes.en.md)

The GUI writes to `%LOCALAPPDATA%\sony-rx1-extras\research-output`. Source scripts `BackupRX1.cmd` and `Unpack.cmd` write under `research-output` in the project.

| Input | How to recognise it | Tested so far |
| --- | --- | --- |
| Filesystem folder | An extracted directory; target files can sit in any nested folder | Camera sample directory 17/17 |
| ZIP or TAR | Plain archives; TAR supports gzip, bz2 and xz | Synthetic archives 17/17 |
| Application backup | TPZL · `/dev/nflasha8` · 95 MiB · 946 entries | `0080812147` · 16/17 · missing `key_config.bin` |
| Decoded ext2 image | Bytes `53 EF` at offset `0x438` (ext2 superblock magic) | Synthetic ext2 with nested folders, a 16,468,000-byte file and indirect blocks passes |

Sony retail updaters, full NAND dumps and containers outside these four types are rejected with exit code 1 and a reason. The official open-source `linux-kernel.tar.gz` contains kernel source only and yields 0/17.

## Windows app and scripts

Open RX1.exe and choose Backup & Extract. Reserve 336 MiB on the system drive. For DSC-RX1 firmware 1.00 and code 0080812110 or 0080812147, select Mass Storage and connect the camera. Keep it connected while reading. Extraction follows automatically. Existing images can be opened offline.

### Run from source

For a camera backup, run `Build.cmd` and then double-click `BackupRX1.cmd`. For local files, follow these steps.

1. [Download the project source](https://github.com/yupia1337-crypto/sony-rx1-extras/archive/refs/heads/main.zip) and extract it. Find `Unpack.cmd` at the root. Use Python 3.10+ or double-click [Build.cmd](../build.en.md) once to prepare Python.
2. Drop your folder, ZIP/TAR, TPZL partition backup or ext2 image onto **Unpack.cmd**. Alternatively, double-click it, paste the path and press Enter. Paths with spaces and Chinese characters work.
3. Open `report.json` in `research-output/rx1-…/`. Each run creates a fresh directory, writes the 17 items flat and leaves the input untouched. Start with `libObj.so` and compare `viewUnified4.so` using [E1](experiments.en.md#e1).

Put inputs in `firmware-input/` if you like; Git ignores both `firmware-input/` and `research-output/`. Keep the project source ZIP separate from research inputs.

```console
python -B tools/unpack.py "D:\RX1\nflasha8"
python -B tools/unpack.py "D:\RX1\rootfs.tar.gz"
python -B tools/test_unpack.py
```

The first command reads a TPZL application partition backup, the second reads an archive. Replace the example paths with your own. The third runs all offline tests using synthetic folders, archives, ext2 and TPZL fixtures; no camera or real partition is required.

## Report and error handling

`report.json` keeps one record for each of the 17 files:

- A successful entry has `status: "ok"`, `bytes`, input format `input`, source path `source` and `purpose`. The source path comes from inside the folder, archive or image. It is recorded only and never decides where output is written.
- When the same name appears in several places, `status` is `duplicate / 同名冲突`, `sources` lists every conflicting path and all copies are skipped.
- Missing entries include `detail`; a library with the wrong header is marked `expected ARM ELF32 / 库格式不符` with its source path.
- Libraries must have a 32-bit little-endian ARM ELF shared-object header. The key file is screened by name and size. Total extraction is capped at 64 MiB for the 17 selected files; the input partition itself can be larger (95 MiB for J1).

Exit codes: `0` means all 17 files were collected, `2` means some or all are missing and `1` means input or read failure. These cases return exit code 1 with a specific reason instead of a misleading complete result:

- truncated TPZL header or entry table, out-of-range entry offset or length, invalid LZ77 back-reference, unsupported TPZL layout;
- wrong ext2 superblock magic, truncated image, out-of-range inode table or data block pointer, corrupt directory entry;
- unknown container or unreadable ZIP/TAR.

## Files and research uses

| File | Contents and use |
| --- | --- |
| `libObj.so` | Still-view dispatch, wheel mapping, ISO stepping and setting requests. Start here. |
| `key_config.bin` | Key and wheel indexes for tracing input sources |
| `viewUnified4.so` | ISO picker, Quick Navi and focus area controls for comparison with live view |
| `viewUnified6.so` | Initial setup, reset and media management views |
| `viewUnified7.so` | Saving shooting parameters to memory slots 1/2/3 |
| `viewUnified2.so` | Camera model queries across two code regions |
| `viewUnified3.so` | UI model lookup review |
| `viewUnified5.so` | Synchronous message sends from the UI |
| `viewUnified8.so` | UI coverage control |
| `libMWF.so` | Camera object message IDs, asynchronous calls and array lengths |
| `libSysDef.so` | Object names and categories for cross-checking `libMWF.so` |
| `libInfraCameraProfile.so` | Profile scanning and completion notifications |
| `libbackup.so` | Setting access and backup calls |
| `libBizFw.so` | Framework message waits and receiver tasks |
| `libosal_uipc.so` | Interprocess queues and callback registration interfaces |
| `libosal_utm.so` | Thread creation and subsystem IDs |
| `dataflowInfraFramework.so` | Data flow handoff, distinguishing payload copying from settings interpretation |

## What to check next in an application partition

On the 0080812147 body, the application image contained 447 regular files. The key configuration comes from a settings service. Offline replay of the native reader with an earlier, separately collected `key_config.bin` reproduced 461 key records. Repeating the partition backup is unnecessary for that missing item.

The [J1 owner’s report](https://github.com/huchenz1/sony-rx1-ram-unlock/issues/1#issuecomment-8209117755) identifies an AV firmware path in `/bin/im.elf`. The 0080812147 image also contains a reference there, but no standalone `av-cam.bin`. The physical location remains open.

After extracting your own backup, match the `source` field in the report to the files and continue with the [function map](mapping.en.md), [experiments](experiments.en.md) and [open questions](questions.en.md).

## Implementation and extension points

- `tools/unpack.py`: input detection, shared extraction rules, the `NAMES` list, `PURPOSE` descriptions and `report.json`. Add new research files to `NAMES` and `PURPOSE`.
- `tools/rx1_image.py`: standalone TPZL decoder and read-only ext2 scanner using only the Python standard library, so a fresh source ZIP works without `deps/`. The TPZL decoder and ext2 inode/indirect-block approach adapt `decode_tpzl_image`, `inflate_lz77_4k` and `ext2_locate_file` from [huchenz1/sony-rx1-ram-unlock](https://github.com/huchenz1/sony-rx1-ram-unlock) (MIT license). This repository adds bounds checks, explicit error types, a full directory walk and nested folder support.
- `tools/test_unpack.py`: synthetic folder, ZIP, TAR, ext2 and TPZL tests plus a standalone run from a fresh source folder. Run `python -B tools/test_unpack.py` after changing input formats or extraction rules.

The earlier sample directory yielded 17/17 because it included a separately collected key configuration. The application partition alone yielded 16/17 and the official kernel source archive yielded 0/17.
