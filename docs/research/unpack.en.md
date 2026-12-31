# Extract RX1 research files

[中文](unpack.md) · [Research handbook](README.en.md) · [Function map](mapping.en.md)

**Drop your input onto `Unpack.cmd`.** The tool detects four input types by content, extracts the 17 research files for the original DSC-RX1 and writes a manifest to `research-output/rx1-…/report.json`. No image mounting or administrator rights are needed.

| Input | How to recognise it | Tested so far |
| --- | --- | --- |
| Filesystem folder | An extracted directory; target files can sit in any nested folder | Camera sample directory 17/17 |
| ZIP or TAR | Plain archives; TAR supports gzip, bz2 and xz | Synthetic archives 17/17 |
| TPZL application partition backup | Starts with ASCII `TPZL`. The Japan J1 `/dev/nflasha8` is 99,614,720 bytes (95 MiB) with 946 entries of 64 KiB each | Synthetic TPZL with raw and LZ77 chunks passes; a real J1 partition is pending |
| Decoded ext2 image | Bytes `53 EF` at offset `0x438` (ext2 superblock magic) | Synthetic ext2 with nested folders, a 16,468,000-byte file and indirect blocks passes |

Sony retail updaters, full NAND dumps and containers outside these four types are rejected with exit code 1 and a reason. The official open-source `linux-kernel.tar.gz` contains kernel source only and yields 0/17.

## Windows steps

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

The Japan J1 application partition study gives two directly checkable leads:

- The decoded application filesystem covered 18 directories and 470 entries and had no standalone `av-cam.bin`. That file is not part of the current 17 items; application-layer research can continue without it.
- Searching the decoded image for the filename found one occurrence in `/bin/im.elf` at file offset `0x3430`: `/system/av-cam.bin`, with the complete string `fn=/system/av-cam.bin load=1 debug=1`. Record this loading path separately and use it to trace which physical partition holds `av-cam.bin`.

After extracting your own backup, match the `source` field in the report to the files and continue with the [function map](mapping.en.md), [experiments](experiments.en.md) and [open questions](questions.en.md).

## Implementation and extension points

- `tools/unpack.py`: input detection, shared extraction rules, the `NAMES` list, `PURPOSE` descriptions and `report.json`. Add new research files to `NAMES` and `PURPOSE`.
- `tools/rx1_image.py`: standalone TPZL decoder and read-only ext2 scanner using only the Python standard library, so a fresh source ZIP works without `deps/`. The TPZL decoder and ext2 inode/indirect-block approach adapt `decode_tpzl_image`, `inflate_lz77_4k` and `ext2_locate_file` from [huchenz1/sony-rx1-ram-unlock](https://github.com/huchenz1/sony-rx1-ram-unlock) (MIT license). This repository adds bounds checks, explicit error types, a full directory walk and nested folder support.
- `tools/test_unpack.py`: synthetic folder, ZIP, TAR, ext2 and TPZL tests plus a standalone run from a fresh source folder. Run `python -B tools/test_unpack.py` after changing input formats or extraction rules.

Current results: camera sample directory 17/17, official kernel source archive 0/17, all synthetic ext2 and TPZL tests pass. A real J1 application partition backup has not been verified locally yet. Drop `/dev/nflasha8` onto `Unpack.cmd` when available and the report will list readable files and missing items separately.
