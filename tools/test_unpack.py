"""Offline checks for directories, archives, ext2 images and TPZL partitions."""
from pathlib import Path
import io
import os
import shutil
import struct
import subprocess
import sys
import tarfile
import tempfile
import unittest
import zipfile

from unpack import collect, NAMES
from rx1_image import InputError, decode_tpzl, inflate_lz77_4k

HEADER = b"\x7fELF\x01\x01" + bytes(10) + b"\x03\x00\x28\x00" + bytes(32)


def build_ext2(files, block_size=1024):
    """Build a small ext2 image (1 KiB or 4 KiB blocks, one group) for tests."""
    assert block_size in (1024, 4096)
    bs = block_size
    root = {"dirs": {}, "files": {}}
    for path, content in files.items():
        parts = path.strip("/").split("/")
        node = root
        for part in parts[:-1]:
            node = node["dirs"].setdefault(part, {"dirs": {}, "files": {}})
        node["files"][parts[-1]] = content

    dir_inodes = {}
    file_inodes = {}
    parent_inodes = {"": 2}

    def assign(node, path, inode, next_inode):
        dir_inodes[path] = inode
        for name in sorted(node["files"]):
            child = (path + "/" + name) if path else name
            file_inodes[child] = next_inode
            next_inode += 1
        for name in sorted(node["dirs"]):
            child = (path + "/" + name) if path else name
            child_inode = next_inode
            next_inode += 1
            parent_inodes[child] = inode
            next_inode = assign(node["dirs"][name], child, child_inode, next_inode)
        return next_inode

    inodes_count = max(64, assign(root, "", 2, 3) - 1)
    inode_table_start = 5 if bs == 1024 else 2
    inode_table_blocks = (inodes_count * 128 + bs - 1) // bs
    blocks = [bytearray(bs) for _ in range(inode_table_start + inode_table_blocks)]

    def alloc(content=b""):
        number = len(blocks)
        block = bytearray(bs)
        block[: len(content)] = content
        blocks.append(block)
        return number

    def write_inode(inode, mode, size, pointers, links=1):
        offset = (inode - 1) * 128
        block = blocks[inode_table_start + offset // bs]
        start = offset % bs
        struct.pack_into("<H", block, start, mode)
        struct.pack_into("<I", block, start + 4, size)
        struct.pack_into("<H", block, start + 26, links)
        struct.pack_into("<I", block, start + 28, (size + 511) // 512)
        struct.pack_into("<15I", block, start + 40, *pointers)

    def file_pointers(content):
        if not content:
            return [0] * 15
        data_blocks = []
        for start in range(0, len(content), bs):
            data_blocks.append(alloc(content[start : start + bs]))
        pointers = [0] * 15
        for index, number in enumerate(data_blocks[:12]):
            pointers[index] = number
        rest = data_blocks[12:]
        per = bs // 4
        if rest:
            single = rest[:per]
            pointers[12] = alloc(
                b"".join(struct.pack("<I", number) for number in single).ljust(bs, b"\0")
            )
            rest = rest[per:]
        if rest:
            level2 = []
            for start in range(0, len(rest), per):
                part = rest[start : start + per]
                level2.append(
                    alloc(
                        b"".join(struct.pack("<I", number) for number in part).ljust(bs, b"\0")
                    )
                )
            assert len(level2) <= per, "test image needs triple indirect blocks"
            pointers[13] = alloc(
                b"".join(struct.pack("<I", number) for number in level2).ljust(bs, b"\0")
            )
            rest = rest[per * per :]
            assert not rest
        return pointers

    for path in sorted(file_inodes):
        content = files[path]
        write_inode(file_inodes[path], 0o100644, len(content), file_pointers(content))

    def get_node(path):
        node = root
        if not path:
            return node
        for part in path.split("/"):
            node = node["dirs"][part]
        return node

    for path in sorted(dir_inodes):
        node = get_node(path)
        entries = [(dir_inodes[path], b".", 2), (parent_inodes[path], b"..", 2)]
        for name in sorted(node["files"]):
            child = (path + "/" + name) if path else name
            entries.append((file_inodes[child], name.encode(), 1))
        for name in sorted(node["dirs"]):
            child = (path + "/" + name) if path else name
            entries.append((dir_inodes[child], name.encode(), 2))
        data = bytearray()
        for index, (child, name, file_type) in enumerate(entries):
            base = 8 + len(name)
            record = (base + 3) & ~3
            if index == len(entries) - 1:
                record = bs - len(data)
            assert record >= base
            data += struct.pack("<IHBB", child, record, len(name), file_type)
            data += name + bytes(record - base)
        assert len(data) == bs
        block = alloc(data)
        write_inode(dir_inodes[path], 0o040755, bs, [block] + [0] * 14, links=2)

    total_blocks = len(blocks)
    group_desc_block = 2 if bs == 1024 else 1
    struct.pack_into(
        "<IIIHHHHIII", blocks[group_desc_block], 0, 0, 0, inode_table_start, 0, 0, 0, 0, 0, 0, 0
    )
    sb = blocks[1] if bs == 1024 else blocks[0]
    sb_offset = 0 if bs == 1024 else 1024
    struct.pack_into("<I", sb, sb_offset + 0x00, inodes_count)
    struct.pack_into("<I", sb, sb_offset + 0x04, total_blocks)
    struct.pack_into("<I", sb, sb_offset + 0x14, 1 if bs == 1024 else 0)
    struct.pack_into("<I", sb, sb_offset + 0x18, 0 if bs == 1024 else 2)
    struct.pack_into("<I", sb, sb_offset + 0x20, 65536)
    struct.pack_into("<I", sb, sb_offset + 0x28, inodes_count)
    struct.pack_into("<H", sb, sb_offset + 0x38, 0xEF53)
    struct.pack_into("<H", sb, sb_offset + 0x3A, 1)
    struct.pack_into("<I", sb, sb_offset + 0x4C, 1)
    struct.pack_into("<H", sb, sb_offset + 0x54, 11)
    struct.pack_into("<H", sb, sb_offset + 0x58, 128)
    struct.pack_into("<I", sb, sb_offset + 0x60, 2)
    return b"".join(bytes(block) for block in blocks)


def raw_chunk(chunk):
    return b"\x0f\x00" + struct.pack("<H", len(chunk)) + chunk


def lz77_literal_chunk(chunk):
    assert len(chunk) == 4096
    out = bytearray(b"\xf0")
    for start in range(0, 4096, 8):
        out.append(0)
        out.extend(chunk[start : start + 8])
    out.extend(b"\x01\x00\x00")
    return bytes(out)


def encode_entry(chunk, lz77_first=False):
    out = bytearray()
    for start in range(0, 65536, 4096):
        part = chunk[start : start + 4096]
        if lz77_first and start == 0:
            out.extend(lz77_literal_chunk(part))
        else:
            out.extend(raw_chunk(part))
    return bytes(out)


def build_tpzl(ext2, lz77_first=True):
    entries = 0x1D90 // 8
    entry_size = 65536
    capacity = entries * entry_size
    assert len(ext2) <= capacity
    table_end = 0x18 + 0x1D90
    data = bytearray()
    zero_entry = encode_entry(bytes(entry_size))
    zero_offset = table_end
    data.extend(zero_entry)
    table = []
    for index in range(entries):
        start = index * entry_size
        if start >= len(ext2):
            table.append((zero_offset, len(zero_entry)))
            continue
        chunk = ext2[start : start + entry_size].ljust(entry_size, b"\0")
        if chunk == bytes(entry_size):
            table.append((zero_offset, len(zero_entry)))
            continue
        encoded = encode_entry(chunk, lz77_first and index == 0)
        offset = table_end + len(data)
        data.extend(encoded)
        table.append((offset, len(encoded)))
    header = struct.pack("<4sIII", b"TPZL", 16, 0x18, 0x1D90) + bytes(8)
    table_bytes = b"".join(struct.pack("<II", offset, length) for offset, length in table)
    assert len(table_bytes) == 0x1D90
    return header + table_bytes + bytes(data)


class Extraction(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.src = self.base / "sample 样本"
        self.src.mkdir()
        self.dest = self.base / "out"

    def test_full_set(self):
        for name in NAMES:
            (self.src / name).write_bytes(HEADER if name.endswith(".so") else b"keys")
        (self.src / "private.json").write_text("ignore")
        archive = self.base / "test.tar.gz"
        with tarfile.open(archive, "w:gz") as t:
            t.add(self.src, "root")
        package = self.base / "test.zip"
        with zipfile.ZipFile(package, "w") as z:
            for item in self.src.iterdir():
                z.write(item, "usr/lib/" + item.name)
        folders = set()
        for source, kind in ((self.src, "directory"), (archive, "tar"), (package, "zip")):
            out, report = collect(source, self.dest)
            folders.add(out)
            self.assertEqual(sum(r["status"] == "ok" for r in report.values()), 17)
            self.assertEqual({p.name for p in out.iterdir()}, set(NAMES) | {"report.json"})
            self.assertEqual({item["input"] for item in report.values()}, {kind})
            self.assertTrue(all(item["source"] and item["purpose"] for item in report.values()))
        self.assertEqual(len(folders), 3)

    def test_partial(self):
        package = self.base / "partial.zip"
        with zipfile.ZipFile(package, "w") as z:
            z.writestr("a/libObj.so", HEADER)
            z.writestr("b/libObj.so", HEADER)
            z.writestr("libMWF.so", b"bad")
            z.writestr("../../key_config.bin", b"keys")
        out, report = collect(package, self.dest)
        self.assertTrue(report["libObj.so"]["status"].startswith("duplicate"))
        self.assertEqual(report["libObj.so"]["sources"], ["a/libObj.so", "b/libObj.so"])
        self.assertTrue(report["libMWF.so"]["status"].startswith("expected"))
        self.assertTrue(report["libSysDef.so"]["status"].startswith("missing"))
        self.assertIn("detail", report["libSysDef.so"])
        self.assertFalse((self.base / "key_config.bin").exists())
        self.assertEqual({p.name for p in out.iterdir()}, {"report.json", "key_config.bin"})

    def test_unknown(self):
        unknown = self.base / "unknown.dat"
        unknown.write_bytes(b"unknown")
        with self.assertRaises(ValueError):
            collect(unknown, self.dest)

    def test_ext2_large_file_and_nested_paths(self):
        large = HEADER + (bytes(range(256)) * ((16468000 - len(HEADER)) // 256 + 1))[: 16468000 - len(HEADER)]
        self.assertEqual(len(large), 16468000)
        files = {
            "lib/libObj.so": large,
            "lib/sub/libMWF.so": HEADER + b"mwf",
            "system/key_config.bin": b"keys-123",
            "lib/libSysDef.so": b"bad",
            "bin/im.elf": b"not a research target",
        }
        image = self.base / "decoded ext2.img"
        image.write_bytes(build_ext2(files))
        out, report = collect(image, self.dest)
        self.assertEqual({item["input"] for item in report.values()}, {"ext2"})
        self.assertEqual(report["libObj.so"]["status"], "ok")
        self.assertEqual(report["libObj.so"]["bytes"], 16468000)
        self.assertEqual(report["libObj.so"]["source"], "/lib/libObj.so")
        self.assertEqual((out / "libObj.so").read_bytes(), large)
        self.assertEqual(report["libMWF.so"]["source"], "/lib/sub/libMWF.so")
        self.assertEqual((out / "libMWF.so").read_bytes(), HEADER + b"mwf")
        self.assertEqual(report["key_config.bin"]["source"], "/system/key_config.bin")
        self.assertEqual((out / "key_config.bin").read_bytes(), b"keys-123")
        self.assertTrue(report["libSysDef.so"]["status"].startswith("expected"))
        self.assertTrue(report["viewUnified4.so"]["status"].startswith("missing"))
        self.assertEqual(
            {p.name for p in out.iterdir()},
            {"report.json", "libObj.so", "libMWF.so", "key_config.bin"},
        )

    def test_ext2_duplicate_sources(self):
        files = {
            "a/libObj.so": HEADER,
            "b/libObj.so": HEADER,
            "system/key_config.bin": b"keys",
        }
        image = self.base / "duplicate.img"
        image.write_bytes(build_ext2(files))
        out, report = collect(image, self.dest)
        self.assertTrue(report["libObj.so"]["status"].startswith("duplicate"))
        self.assertEqual(set(report["libObj.so"]["sources"]), {"/a/libObj.so", "/b/libObj.so"})
        self.assertEqual({p.name for p in out.iterdir()}, {"report.json", "key_config.bin"})

    def test_ext2_4k_blocks(self):
        files = {
            "lib/libObj.so": HEADER + b"obj" * 200,
            "system/key_config.bin": b"keys-4k",
        }
        image = self.base / "ext2-4k.img"
        image.write_bytes(build_ext2(files, block_size=4096))
        out, report = collect(image, self.dest)
        self.assertEqual(report["libObj.so"]["status"], "ok")
        self.assertEqual((out / "libObj.so").read_bytes(), files["lib/libObj.so"])
        self.assertEqual((out / "key_config.bin").read_bytes(), b"keys-4k")

    def test_tpzl_wrapped_ext2(self):
        files = {
            "lib/libObj.so": HEADER + b"obj" * 1000,
            "lib/sub/libMWF.so": HEADER + b"mwf",
            "system/key_config.bin": b"keys-123",
            "lib/libSysDef.so": b"bad",
        }
        ext2 = build_ext2(files)
        tpzl = self.base / "nflasha8"
        tpzl.write_bytes(build_tpzl(ext2, lz77_first=True))
        decoded = decode_tpzl(tpzl.read_bytes())
        self.assertEqual(decoded[: len(ext2)], ext2)
        self.assertEqual(decoded[len(ext2) :], bytes(len(decoded) - len(ext2)))
        out, report = collect(tpzl, self.dest)
        self.assertEqual({item["input"] for item in report.values()}, {"tpzl"})
        self.assertEqual(report["libObj.so"]["status"], "ok")
        self.assertEqual(report["libObj.so"]["source"], "/lib/libObj.so")
        self.assertEqual((out / "libObj.so").read_bytes(), files["lib/libObj.so"])
        self.assertEqual((out / "libMWF.so").read_bytes(), files["lib/sub/libMWF.so"])
        self.assertEqual((out / "key_config.bin").read_bytes(), b"keys-123")
        self.assertTrue(report["libSysDef.so"]["status"].startswith("expected"))
        self.assertTrue(report["viewUnified4.so"]["status"].startswith("missing"))

    def test_tpzl_errors(self):
        good = build_tpzl(build_ext2({"lib/libObj.so": HEADER}))
        truncated = self.base / "truncated.bin"
        truncated.write_bytes(good[:0x100])
        with self.assertRaises(ValueError) as caught:
            collect(truncated, self.dest)
        self.assertIn("TPZL", str(caught.exception))

        bad_entry = bytearray(good)
        struct.pack_into("<II", bad_entry, 0x18, len(good) + 100, 16)
        out_of_range = self.base / "out_of_range.bin"
        out_of_range.write_bytes(bad_entry)
        with self.assertRaises(ValueError) as caught:
            collect(out_of_range, self.dest)
        self.assertIn("out of range", str(caught.exception))

        unsupported = bytearray(good)
        struct.pack_into("<I", unsupported, 4, 15)
        unsupported_path = self.base / "unsupported.bin"
        unsupported_path.write_bytes(unsupported)
        with self.assertRaises(ValueError) as caught:
            collect(unsupported_path, self.dest)
        self.assertIn("Unsupported TPZL layout", str(caught.exception))

    def test_corrupt_ext2(self):
        good = build_ext2({"lib/libObj.so": HEADER})
        truncated = self.base / "short.img"
        truncated.write_bytes(good[:2048])
        with self.assertRaises(ValueError) as caught:
            collect(truncated, self.dest)
        self.assertIn("Truncated ext2", str(caught.exception))

        broken = bytearray(good)
        broken[0x438:0x43A] = b"\x00\x00"
        broken_path = self.base / "broken.img"
        broken_path.write_bytes(broken)
        with self.assertRaises(ValueError) as caught:
            collect(broken_path, self.dest)
        self.assertIn("ext2", str(caught.exception))

    def test_lz77_validation(self):
        data = bytes(range(256)) * 16
        stream = io.BytesIO(lz77_literal_chunk(data))
        self.assertEqual(inflate_lz77_4k(stream), data)
        with self.assertRaises(InputError):
            inflate_lz77_4k(io.BytesIO(b"\xf0\x01\x00\x08"))
        with self.assertRaises(InputError):
            inflate_lz77_4k(io.BytesIO(b"\x0f\x00\x05\x00abc"))

    def test_fresh_source_standalone(self):
        fresh = self.base / "fresh source 全新"
        (fresh / "tools").mkdir(parents=True)
        for name in ("Unpack.cmd", "tools/unpack.py", "tools/rx1_image.py"):
            shutil.copy2(Path(__file__).resolve().parents[1] / name, fresh / name)
        files = {name: (HEADER if name.endswith(".so") else b"keys") for name in NAMES}
        image = self.base / "fresh input 输入" / "nflasha8"
        image.parent.mkdir()
        image.write_bytes(build_tpzl(build_ext2(files)))
        env = os.environ.copy()
        env.pop("PYTHONPATH", None)
        env["RX1_UNATTENDED"] = "1"
        result = subprocess.run(
            [sys.executable, "-B", "-X", "utf8", str(fresh / "tools" / "unpack.py"), str(image)],
            cwd=fresh,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("17/17", result.stdout)
        outputs = list((fresh / "research-output").glob("rx1-*"))
        self.assertEqual(len(outputs), 1)
        self.assertTrue((outputs[0] / "report.json").is_file())
        self.assertEqual(len(list(outputs[0].glob("*.so"))), 16)

        broken = self.base / "broken tpzl"
        broken.write_bytes(b"TPZL" + bytes(20))
        failed = subprocess.run(
            [sys.executable, "-B", "-X", "utf8", str(fresh / "tools" / "unpack.py"), str(broken)],
            cwd=fresh,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        self.assertEqual(failed.returncode, 1)
        self.assertIn("TPZL", failed.stderr)

        if os.name == "nt":
            cmd_input = self.base / "cmd input 输入" / "sample.zip"
            cmd_input.parent.mkdir()
            with zipfile.ZipFile(cmd_input, "w") as z:
                for name in NAMES:
                    z.writestr("lib/" + name, HEADER if name.endswith(".so") else b"keys")
            cmd = subprocess.run(
                f'cmd /c ""{fresh / "Unpack.cmd"}" "{cmd_input}""',
                cwd=self.base,
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(cmd.returncode, 0, cmd.stdout + cmd.stderr)
            self.assertIn("17/17", cmd.stdout)


if __name__ == "__main__":
    unittest.main()
