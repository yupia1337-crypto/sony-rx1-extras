"""Integration checks for the desktop archive workflow without hardware."""
from contextlib import nullcontext, redirect_stdout
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import desktop
from tools import archive_ui, backup_rx1
from test_unpack import build_ext2, build_tpzl, HEADER


class ArchiveUI(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name) / "中文 sample"
        self.home.mkdir()
        self.env = Mock()
        self.source = self.home / "离线 image.img"
        self.image = build_tpzl(build_ext2({"lib/libObj.so":HEADER}))

    def invoke(self, action):
        log = io.StringIO()
        with redirect_stdout(log), patch.dict(os.environ, RX1_EXTRACT_PATH=str(self.source)):
            code = archive_ui.run(action, self.home, self.env, desktop.classify)
        return code, [json.loads(line) for line in log.getvalue().splitlines()]

    def test_offline(self):
        self.source.write_bytes(self.image)
        code, events = self.invoke("extract")
        self.env.assert_not_called()
        self.assertEqual(code, 0)
        steps = [e["done"] for e in events if e["stage"]=="decode"]
        self.assertEqual(steps, sorted(steps))
        self.assertEqual(steps[-1], 946)
        result = events[-1]
        self.assertEqual(result["stage"], "result")
        self.assertEqual(len(result["rows"]), 17)
        self.assertEqual(sum(row["status"]=="ok" for row in result["rows"]), 1)
        self.assertTrue((Path(result["folder"]) / "report.json").exists())

    def test_online_simulation(self):
        self.env.return_value = "connected", (None, None, None)
        camera = Mock(spec=["readFile"])
        camera.readFile.side_effect = lambda path, sink: sink.write(self.image)
        with patch.object(archive_ui.rx1,"single_instance",return_value=nullcontext()), \
             patch.object(backup_rx1,"backup_session",return_value=nullcontext(camera)):
            code, events = self.invoke("backup")
        self.assertEqual(code, 0)
        self.assertEqual([e["stage"] for e in events[:3]], ["connect","read","saved"])
        result = events[-1]
        self.assertEqual(result["stage"], "result")
        self.assertEqual(result["size"], len(self.image))
        self.assertTrue((Path(result["folder"]) / "application.img").exists())

    def test_absent(self):
        self.env.return_value = "absent", None
        code, events = self.invoke("backup")
        self.assertEqual((code, events[-1]["code"]), (1,"absent"))

    def test_bad_image(self):
        self.source.write_bytes(b"TPZL")
        code, events = self.invoke("extract")
        self.assertEqual((code, events[-1]["code"]), (1,"format"))
        self.env.assert_not_called()

    def test_preserve_failed_image(self):
        self.env.return_value = "connected", (None,None,None)
        cam=Mock(spec=["readFile"])
        cam.readFile.side_effect = lambda path,sink: sink.write(b"TPZL")
        with patch.object(archive_ui.rx1,"single_instance",return_value=nullcontext()), \
             patch.object(backup_rx1,"backup_session",return_value=nullcontext(cam)):
            code, events = self.invoke("backup")
        self.assertEqual((code,events[-1]["code"]), (1,"saved_error"))
        self.assertTrue((Path(events[1]["folder"]) / "application.img").is_file())
