"""0.02.00。合成输入，只测试固定 ISO 选择行为。"""
import unittest

from iso_step import FIXED_ENUMS, FIXED_ISOS, target_iso, target_wrapper_iso


class IsoStepTests(unittest.TestCase):
    def test_examples_and_sign(self):
        allowed = [400, 500, 640, 800]
        current = 400
        for expected in [500, 640, 800]:
            current = target_iso(current, allowed, 1)
            self.assertEqual(current, expected)
        self.assertEqual(target_iso(current, allowed, -3), 400)
        self.assertEqual(target_iso(400, allowed, 2), 640)
        self.assertEqual(target_iso(500, allowed, 0), 500)

    def test_uses_only_allowed_and_clamps(self):
        allowed = (100, 200, 400, 800)
        for steps, expected in [(-100, 100), (-1, 200), (1, 800), (10**30, 800)]:
            self.assertEqual(target_iso(400, allowed, steps), expected)
        self.assertEqual(target_iso(100, allowed, -1), 100)
        self.assertEqual(target_iso(800, allowed, 1), 800)
        self.assertEqual(target_iso(200, [200], 1), 200)
        self.assertEqual(target_iso(500, allowed, 1), 500)

    def test_special_values_and_invalid_input(self):
        for current in [None, 0, "AUTO", "MFNR", "400", -1, 999, 32000, 400.0, True]:
            self.assertIs(target_iso(current, FIXED_ISOS, 1), current)
        for flag in (True, None):
            self.assertEqual(target_iso(400, FIXED_ISOS, 1, multi_frame=flag), 400)
        for invalid in [[], None, range(400, 10**30), [400, 500, 500], [500, 400], [0, 400, 500],
                        [400, 500.0], [400, 1234], "400", [400, 500, 51200]]:
            self.assertEqual(target_iso(400, invalid, 1), 400)
        for steps in [True, 1.0, None, "1"]:
            self.assertEqual(target_iso(400, FIXED_ISOS, steps), 400)

    def test_wrapper_domain_separates_auto_multi_frame_and_ranges(self):
        for current in [*range(0x2E), 0x4A, 0x4B, 0x4C, 0x4D, -1, 0xFF]:
            self.assertEqual(target_wrapper_iso(current, FIXED_ENUMS, 1), current)
        self.assertEqual(target_wrapper_iso(0x37, [0x37, 0x39], 1), 0x39)
        self.assertEqual(target_wrapper_iso(0x37, range(0x2E, 0x4A), 1), 0x38)
        self.assertEqual(target_wrapper_iso(0x37, [0x02, 0x37, 0x38], 1), 0x37)
        self.assertEqual(target_wrapper_iso(0x37, [400, 500], 1), 0x37)

    def test_every_fixed_position_with_skips_and_both_limits(self):
        for stride in (1, 2, 3):
            values, enums = FIXED_ISOS[::stride], FIXED_ENUMS[::stride]
            for index, current in enumerate(values):
                for steps in range(-30, 31):
                    path = values[index:] if steps >= 0 else values[index::-1]
                    expected = path[min(abs(steps), len(path) - 1)]
                    self.assertEqual(target_iso(current, values, steps), expected)
                    self.assertEqual(target_wrapper_iso(enums[index], enums, steps),
                                     enums[values.index(expected)])


if __name__ == "__main__":
    unittest.main()
