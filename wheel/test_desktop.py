"""No USB hardware, no Windows events, no persistent user records."""
import contextlib
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import json

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root), str(root / 'tools')]
import desktop


class DesktopTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.record = Path(tmp.name) / 'pending.json'
        for name, value in [('environment', ('connected', ())),
                            ('rx1.single_instance', contextlib.nullcontext()),
                            ('rx1.execute', 'original')]:
            mock = patch('desktop.' + name, return_value=value)
            setattr(self, name.split('.')[-1], mock.start())
            self.addCleanup(mock.stop)

    def test_startup_never_opens_session(self):
        self.assertEqual(desktop.handle('probe', self.record), 'connected')
        self.execute.assert_not_called()

    def test_connection_errors_block_all_operations(self):
        for state in ('absent','multiple','mode','driver','library','windows'):
            self.environment.return_value = (state, None)
            for action in ('status','apply','restore'):
                self.assertEqual(desktop.handle(action, self.record), state)
        self.execute.assert_not_called()

    def test_missing_and_damaged_record(self):
        self.assertEqual(desktop.handle('restore', self.record),'record')
        self.record.write_text('broken')
        self.assertEqual(desktop.handle('restore', self.record),'record')
        self.assertEqual(desktop.handle('apply', self.record),'record')
        self.execute.assert_not_called()

    def test_active_on_another_pc(self):
        self.execute.return_value = 'active'
        self.assertEqual(desktop.handle('status', self.record),'active_alone')
        self.execute.return_value = 'incomplete'
        self.assertEqual(desktop.handle('status', self.record),'record')

    def test_valid_local_journal(self):
        self.record.write_text(json.dumps(desktop.rx1.iso.record(0x810004c0)))
        for state in ('active', 'incomplete', 'original'):
            self.execute.return_value = state
            self.assertEqual(desktop.handle('status', self.record),state)

    def test_errors(self):
        self.assertEqual(desktop.classify(SystemExit('ABORT: expected firmware 1.00.')), 'model')
        self.assertEqual(desktop.classify(RuntimeError('Unexpected RX1 setting')), 'settings')
        self.assertEqual(desktop.classify(RuntimeError('Timed out waiting')), 'timeout')
        self.assertEqual(desktop.classify(RuntimeError('Interrupted')), 'failed')
