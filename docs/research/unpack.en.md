# Extract RX1 research files

[中文](unpack.md) · [Research handbook](README.en.md) · [Function map](mapping.en.md)

**Check your input first.** Earlier research used 16 libraries and a key configuration collected from an original DSC-RX1. The tool extracts these files by name from a directory, ZIP or TAR containing them. The camera sample directory yielded 17/17. The official open-source `linux-kernel.tar.gz` contains kernel source and yielded 0/17.

For a Sony updater, proprietary container or raw partition image, obtain an unpacked filesystem first. This step remains unverified without an original RX1 update sample. You can still run the [five-minute offline exercise](README.en.md) without any camera files.

## Windows steps

1. [Download the project source](https://github.com/yupia1337-crypto/sony-rx1-extras/archive/refs/heads/main.zip) and extract it. Find `Unpack.cmd` at the root. Use Python 3.10+ or double-click [Build.cmd](../build.en.md) once to prepare Python.
2. Drop your filesystem directory or one archive onto **Unpack.cmd**. Alternatively, double-click it, paste the input path and press Enter. Keep the project ZIP separate from your input.
3. Open `report.json` in `research-output/rx1-…/`. Each run creates a fresh flat directory and keeps the originals. Start with `libObj.so` and compare `viewUnified4.so` using [E1](experiments.en.md#e1).

```console
python -B tools/unpack.py "D:\RX1\rootfs.tar.gz"
python -B tools/test_unpack.py
```

Replace the example path in the first command with your actual path on any platform. The second command tests synthetic fixtures. Plain TAR and gzip, bz2 or xz TAR files are supported. Directories inside an archive are searched recursively. Supply nested archives separately.

## Files and research uses

| File | What we checked |
| --- | --- |
| `libObj.so` | Start here for still-view dispatch, wheel mapping, ISO stepping and setting requests |
| `key_config.bin` | Key and wheel indexes for tracing input sources |
| `viewUnified4.so` | ISO picker, Quick Navi and focus area controls for comparison with live view |
| `viewUnified6.so` | Initial setup, reset and media management views |
| `viewUnified7.so` | Saving shooting parameters to memory slots 1/2/3 |
| `viewUnified2.so` | Camera model queries across two code regions, including 11 initially missed |
| `viewUnified3.so` | UI model lookup review with one candidate |
| `viewUnified5.so` | Three synchronous message sends from the UI |
| `viewUnified8.so` | UI coverage control with no matching model query identified in this pass |
| `libMWF.so` | Camera object message IDs, asynchronous calls and array lengths |
| `libSysDef.so` | Object names and categories for cross-checking libMWF |
| `libInfraCameraProfile.so` | Profile scanning and completion notifications, checking for import |
| `libbackup.so` | Setting access and backup interface checks |
| `libBizFw.so` | Framework message waits and receiver identification |
| `libosal_uipc.so` | Interprocess queues and callback registration interfaces |
| `libosal_utm.so` | Thread creation and subsystem IDs |
| `dataflowInfraFramework.so` | Data flow handoff, distinguishing payload copying from settings interpretation |

## Reading the report

Exit code 0 means all 17 files were collected, 2 means some or all are missing and 1 indicates input or read failure. For `missing` check the filesystem. For `duplicate` select a specific version directory. All conflicting copies are skipped. Libraries must have a 32-bit little-endian ARM ELF shared-object header. The key file is screened by name and size. Total extraction limit is 64 MiB. Confirm model and version from the source.

`key_settings.json` and camera properties came from runtime observations. Menu branches, configuration paths and replay results came from later analysis. The tool generates an extraction report. Git ignores both the optional `firmware-input/` directory and the output directory.
