"""In-memory tests. No USB modules or device handles are used."""
import contextlib
import io
from pathlib import Path
import struct
import tempfile
import unittest

import rx1_wheel as t


class MockTable:
    def __init__(self):
        self.page = bytearray(4096)
        self.pa = 0x81000000
        self.fields = {
            0xE8A3F8: (t.BASE + 0xEB03D8,),
            0xE88664: (t.BASE + 0xFBC65C, t.BASE + 0xFBC660, t.BASE + 0xFBC62E),
            0xFBC62C: (1 << 16,),
            0xFBC65C: (2, t.BASE + 0xEB0614),
        }
        for addr in [t.FIRST, t.SECOND]:
            struct.pack_into("<14I", self.page, addr % 4096, *t.IDENTITY, addr, 6)
        struct.pack_into("<2I", self.page, 0x614, t.FIRST + 48, t.SECOND + 48)
        self.writes = []
        self.cut = None
        self.bad_alias = False

    def va2pa(self, addr):
        return self.pa + addr % 4096, 0

    def read_va(self, addr, n):
        if addr - t.BASE in self.fields:
            return struct.pack("<%dI" % (n // 4), *self.fields[addr - t.BASE])
        return self.readMemory(self.va2pa(addr)[0], n)

    def readMemory(self, addr, n):
        pos = addr % 4096
        if addr >= 0xC0000000 and self.bad_alias:
            return bytes(n)
        return bytes(self.page[pos:pos + n])

    def writeMemory(self, addr, data):
        if addr != self.va2pa(t.PAIR)[0] or len(data) != 16:
            raise AssertionError("Outside group 1 test pairs")
        self.writes.append(struct.unpack("<4I", data))
        pos = addr % 4096
        cut, self.cut = self.cut, None
        part = data[:cut]
        self.page[pos:pos + len(part)] = part
        if cut is not None:
            raise OSError("Mock transfer interrupted")


class TrialTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "pending.json"
        self.cam = MockTable()
        self.before = bytes(self.cam.page)

    def call(self, action="test-m400"):
        with contextlib.redirect_stdout(io.StringIO()):
            t.run(self.cam, self.cam, action, self.path)

    def test_transaction(self):
        self.call("status")
        self.assertFalse(self.cam.writes)
        self.call()
        self.assertTrue(self.path.is_file())
        self.assertEqual(self.cam.writes, [t.TRIAL])
        with self.assertRaises(RuntimeError):
            self.call()
        self.call("restore")
        self.assertEqual(self.cam.writes, [t.TRIAL, t.ORIGINAL])
        self.assertEqual(self.cam.page, self.before)
        self.assertFalse(self.path.exists())

    def test_interrupted_transfer(self):
        for cut in range(17):
            with self.subTest(cut=cut):
                self.cam.cut = cut
                with self.assertRaises(OSError):
                    self.call()
                self.assertEqual(self.cam.page, self.before)
                self.assertFalse(self.path.exists())

    def test_no_overwrite(self):
        for pos in (0x4B8, 0x4C0, 0x4EC, 0x5B8, 0x614):
            self.cam.page[pos] ^= 1
            with self.assertRaises(RuntimeError):
                self.call()
            self.cam.page[pos] ^= 1
        self.cam.bad_alias = True
        with self.assertRaises(RuntimeError):
            self.call()
        self.cam.bad_alias = False
        self.cam.fields[0xFBC62C] = (0,)
        with self.assertRaises(RuntimeError):
            self.call()
        self.assertFalse(self.cam.writes)

    def test_unrelated_change(self):
        self.call()
        self.cam.page[0x4C0] = 0xFF
        with self.assertRaises(RuntimeError):
            self.call("restore")
        self.assertTrue(self.path.is_file())
        self.assertEqual(self.cam.writes, [t.TRIAL])

    def test_lost_or_already_reset(self):
        with self.assertRaises(FileNotFoundError):
            self.call("restore")
        self.call()
        self.cam.page[:] = self.before
        self.call("restore")
        self.assertEqual(self.cam.writes, [t.TRIAL])
        self.assertFalse(self.path.exists())


if __name__ == "__main__":
    unittest.main()
