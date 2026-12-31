"""Offline archive and directory checks with synthetic data."""
from pathlib import Path
import tarfile
import tempfile
import unittest
import zipfile

from unpack import collect, NAMES

HEADER = b"\x7fELF\x01\x01" + bytes(10) + b"\x03\x00\x28\x00" + bytes(32)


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
        for source in (self.src, archive, package):
            out, report = collect(source, self.dest)
            folders.add(out)
            self.assertEqual(sum(r["status"] == "ok" for r in report.values()), 17)
            self.assertEqual({p.name for p in out.iterdir()}, set(NAMES) | {"report.json"})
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
        self.assertTrue(report["libMWF.so"]["status"].startswith("expected"))
        self.assertTrue(report["libSysDef.so"]["status"].startswith("missing"))
        self.assertFalse((self.base / "key_config.bin").exists())
        self.assertEqual({p.name for p in out.iterdir()}, {"report.json", "key_config.bin"})

    def test_unknown(self):
        unknown = self.base / "unknown.dat"
        unknown.write_bytes(b"unknown")
        with self.assertRaises(ValueError):
            collect(unknown, self.dest)


if __name__ == "__main__":
    unittest.main()
