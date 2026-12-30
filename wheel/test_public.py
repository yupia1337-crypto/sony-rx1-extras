"""Public entry point tests. All USB devices and transitions are simulated."""
import contextlib
import io
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from test_all_modes import Table
import rx1


class LoaderTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "pending.json"
        self.cam = Table()
        self.ready = False
        self.msc = Mock()
        self.service = Mock()
        self.device = NS(idProduct=0x052C)
        self.msc.listDevices.return_value = [self.device]
        self.service.listDevices.side_effect = lambda vendor: [1] if self.ready else []
        self.switch = Mock()
        self.switch.authenticate.side_effect = lambda: setattr(self, 'ready', True)
        self.session = Mock()
        self.session.stop.side_effect = lambda: setattr(self, 'ready', False)
        self.sony = Mock()
        self.sony.SonySenserCamera.return_value = self.cam
        self.sony.SonySenserAuthDevice.side_effect = [self.switch, self.session] * 5
        self.up = Mock(PGD_0080812110=0x82400000)
        self.up.ArmPgdWalker.return_value = self.cam
        self.deps = self.sony, NS(MscContext=lambda: self.msc, VendorSpecificContext=lambda: self.service), self.up

    def call(self, action):
        with contextlib.redirect_stdout(io.StringIO()) as output:
            rx1.execute(action, self.path, self.deps)
        return output.getvalue()

    def test_public_round_trip(self):
        before = bytes(self.cam.page)
        self.assertIn("Original", self.call("status"))
        self.assertFalse(self.cam.writes)
        self.assertIn("Active", self.call("apply"))
        self.assertTrue(self.path.is_file())
        self.assertEqual(len(self.cam.writes), 15)
        self.assertIn("Active", self.call("status"))
        self.call("restore")
        self.assertEqual(self.cam.page, before)
        self.assertFalse(self.path.exists())
        self.assertEqual(self.session.stop.call_count, 4)
        self.assertEqual(self.up.check_rx1_0080812110.call_count, 4)

    def test_reject_layout_before_service(self):
        self.up.check_rx1_0080812110.side_effect = SystemExit("Wrong firmware")
        with self.assertRaises(SystemExit):
            self.call("apply")
        self.switch.start.assert_not_called()
        self.assertFalse(self.cam.writes)

    def test_ambiguous_camera(self):
        self.msc.listDevices.return_value = [self.device, self.device]
        with self.assertRaises(RuntimeError):
            self.call("apply")
        self.switch.start.assert_not_called()

    def test_invalid_state_closes_session(self):
        self.cam.page[0x734] ^= 1
        with self.assertRaises(RuntimeError):
            self.call("apply")
        self.session.stop.assert_called_once()
        self.assertFalse(self.cam.writes)

    def test_restore_needs_record(self):
        with self.assertRaises(RuntimeError):
            self.call("restore")
        self.msc.listDevices.assert_not_called()

    def test_interrupted_apply(self):
        self.cam.fail = (6, 2, False)
        before = bytes(self.cam.page)
        with self.assertRaises(OSError):
            self.call("apply")
        self.session.stop.assert_called_once()
        self.assertEqual(self.cam.page, before)
        self.assertFalse(self.path.exists())
