"""Offline tests for the exported profiles and the desktop LUT."""
from collections import namedtuple
import json
from pathlib import Path
from types import SimpleNamespace
import unittest

import pasm_profile as p

ROOT = Path(__file__).resolve().parent


def load(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


class Profiles(unittest.TestCase):
    def test_lut(self):
        lines = (ROOT / "YUPIA-Club-RX1-0.03.00.cube").read_text().splitlines()
        self.assertIn("LUT_3D_SIZE 33", lines)
        rows = [line.split() for line in lines if line[:1].isdigit()]
        self.assertEqual(len(rows), 33 ** 3)
        self.assertTrue(all(len(row) == 3 and all(0 <= float(v) <= 1 for v in row) for row in rows))

    def test_scn(self):
        data = load("yangtao-scn-0.03.00.json")
        level = [data["planes"]]
        for width in [3, 5, 9, 9]:
            self.assertTrue(all(len(row) == width for row in level))
            level = [v for row in level for v in row]
        self.assertTrue(all(type(v) is int and -128 <= v <= 127 for v in level))

    def test_matrices(self):
        for name, field in [("yangtao-deep-0.02.00.json", "hs_daylight"),
                            ("club-flash-0.01.00.json", "hs_daylight_int8")]:
            data = load(name)
            self.assertEqual(list(map(sum, data["matrix_q10"])), [1024] * 3)
            self.assertEqual(len(data[field]), 8)
        red = load("real-red-0.01.00.json")
        self.assertEqual([len(red[k]) for k in ("matrix_q10", "hs_still", "hs_movie")], [9, 24, 24])

    def test_adapter(self):
        spec = namedtuple("ColorPresetSpec", "key description mtx hs_still hs_movie camera_tips")
        old, new = p.colors(load(p.FILE.name))
        slot = SimpleNamespace(key="portrait", enum_id=4, stock_mtx=old[0],
                               stock_hs_still=old[1], stock_hs_movie=old[2])
        result = p.make_spec(slot, spec)
        self.assertEqual((result.mtx, result.hs_still, result.hs_movie), new)
        slot.key = "deep"
        with self.assertRaises(ValueError):
            p.make_spec(slot, spec)
