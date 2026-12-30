"""Offline regression checks for DSC-RX1 0.05.00. No USB modules loaded."""
import contextlib
import io
from pathlib import Path
import struct
import tempfile
import unittest

import rx1_all_modes as m
from test_wheel import MockTable


class Table(MockTable):
    def __init__(self):
        super().__init__()
        self.props = {0x01070316: 25, 0x01070AFD: 0, 0x010709B0: 4, 0x003E000B: 1}
        for i in range(45):
            struct.pack_into("<10I", self.page, 0x72c + i*40, 0, 0, i, *([0xFFFFFFFF]*4), 512, 0, 0)
        struct.pack_into("<3I", self.page, 0xe34, m.ROWS, 45, 45)
        self.fail = None
        self.disconnected = False

    def readBackup(self, key):
        return bytes([self.props[key]])

    def readMemory(self, addr, n):
        if self.disconnected:
            raise OSError("No USB")
        return super().readMemory(addr, n)

    def writeMemory(self, addr, data):
        off = addr - self.pa
        if off == 0x4c0 and len(data) == 16:
            pass
        elif off not in [0x734 + i*40 for i in (0, 30, *range(33, 45))] or len(data) != 4:
            raise AssertionError("Outside test data")
        self.writes.append(off)
        fail = self.fail is not None and self.fail[0] == len(self.writes)
        part = data[:self.fail[1]] if fail else data
        self.page[off:off + len(part)] = part
        if fail:
            self.disconnected = self.fail[2]
            self.fail = None
            raise OSError("Interrupted")


class AllModesTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "pending.json"
        self.cam = Table()
        self.before = bytes(self.cam.page)

    def execute(self, action):
        with contextlib.redirect_stdout(io.StringIO()):
            m.run(self.cam, self.cam, action, self.path)

    def original(self):
        self.assertEqual(self.cam.page, self.before)
        self.assertFalse(self.path.exists())

    def test_order(self):
        self.assertEqual(sorted(m.ORDER), list(range(45)))
        forbidden = {29, 30, 31, 44}
        for ids in ((0,), tuple(range(1, 29)), (32,), tuple(range(33, 44))):
            for i, key in enumerate(ids):
                index = m.ORDER.index(key)
                for step in (-1, 1):
                    neighbour = m.ORDER[(index+step) % 45]
                    if 0 <= i+step < len(ids):
                        self.assertEqual(neighbour, ids[i+step])
                    else:
                        self.assertIn(neighbour, forbidden)

    def test_apply_restore(self):
        self.execute("status")
        self.assertEqual(self.cam.writes, [])
        self.execute("test")
        self.assertEqual(self.cam.writes[-1], 0x4c0)
        self.assertEqual(len(self.cam.writes), 15)
        with self.assertRaises(RuntimeError):
            self.execute("test")
        self.execute("restore")
        self.assertEqual(self.cam.writes[15:], list(reversed(self.cam.writes[:15])))
        self.original()

    def test_each_cut(self):
        for idx, (_, before, _) in enumerate(m.REGIONS):
            for cut in range(len(before)+1):
                with self.subTest(write=idx+1, cut=cut):
                    self.cam = Table()
                    self.cam.fail = idx+1, cut, False
                    with self.assertRaises(OSError):
                        self.execute("test")
                    self.original()

    def test_disconnect_and_second_interruption(self):
        self.cam.fail = 15, 11, True
        with self.assertRaises(OSError):
            self.execute("test")
        self.assertTrue(self.path.is_file())
        self.cam.disconnected = False
        self.cam.fail = 16, 5, True
        with self.assertRaises(OSError):
            self.execute("restore")
        self.cam.disconnected = False
        self.execute("restore")
        self.original()

    def test_restore_after_every_interruption(self):
        for region in range(1, 16):
            with self.subTest(region=region):
                self.cam = Table()
                self.execute("test")
                self.cam.fail = 15 + region, 2, True
                with self.assertRaises(OSError):
                    self.execute("restore")
                self.cam.disconnected = False
                self.execute("restore")
                self.original()

    def test_guard(self):
        for key in self.cam.props:
            self.cam.props[key] ^= 1
            with self.assertRaises(RuntimeError):
                self.execute("test")
            self.cam.props[key] ^= 1
        for off in (0x734, 0x75c, 0xe34, 0x4c0, 0x5c0, 0x728+8):
            self.cam.page[off] ^= 1
            with self.assertRaises(RuntimeError):
                self.execute("test")
            self.cam.page[off] ^= 1
        self.assertEqual(self.cam.writes, [])
        self.path.write_text("pending", encoding="utf-8")
        with self.assertRaises(FileExistsError):
            self.execute("test")
        self.assertEqual(self.path.read_text("utf-8"), "pending")
        self.assertEqual(self.cam.writes, [])

    def test_foreign_changes(self):
        self.execute("test")
        self.cam.page[0x734] = 7
        with self.assertRaises(RuntimeError):
            self.execute("restore")
        self.assertEqual(len(self.cam.writes), 15)
        self.assertTrue(self.path.is_file())

    def test_already_original(self):
        self.execute("test")
        self.cam.page[:] = self.before
        self.execute("restore")
        self.assertEqual(len(self.cam.writes), 15)
        self.original()

    def test_reapply_after_camera_reset(self):
        self.execute("test")
        self.cam.page[:] = self.before
        self.cam.pa += 4096
        self.execute("status")
        self.assertTrue(self.path.is_file())
        self.assertEqual(len(self.cam.writes), 15)
        self.execute("test")
        self.assertEqual(len(list(self.path.parent.glob("observed-original-*.json"))), 1)
        self.assertEqual(len(self.cam.writes), 30)
        self.execute("restore")
        self.original()

    def test_previous_version_preserved(self):
        m.old.journal(self.path, self.cam.pa + 0x4c0)
        with self.assertRaises(FileExistsError):
            self.execute("test")
        self.assertTrue(self.path.is_file())
        self.assertEqual(self.cam.writes, [])


if __name__ == "__main__":
    unittest.main()
