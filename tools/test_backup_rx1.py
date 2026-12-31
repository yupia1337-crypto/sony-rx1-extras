"""Offline-only USB doubles and TPZL/ext2 fixtures. No camera discovery."""
from contextlib import nullcontext, redirect_stdout, redirect_stderr
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import backup_rx1 as app
from test_unpack import HEADER, NAMES, build_ext2, build_tpzl


class BackupTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name) / "模拟 备份"
        output = redirect_stdout(io.StringIO())
        output.__enter__()
        self.addCleanup(output.__exit__, None, None, None)
        errors = redirect_stderr(io.StringIO())
        errors.__enter__()
        self.addCleanup(errors.__exit__, None, None, None)
        self.cam = Mock(spec=["readFile"])

    def send(self, data):
        def transfer(path, sink):
            self.assertEqual(path, "/dev/nflasha8")
            for start in range(0, len(data), 65536):
                sink.write(data[start:start+65536])
        self.cam.readFile.side_effect = transfer

    def usb_pair(self, model, product, version):
        sony, usb = Mock(), Mock()
        usb.MscContext.return_value.listDevices.return_value = [Mock(idProduct=0x052C)]
        usb.VendorSpecificContext.return_value.listDevices.side_effect = [[], [Mock()]]
        sony.SonyExtCmdCamera.return_value.getCameraInfo.return_value = Mock(
            modelName=model, modelCode=product)
        sony.SonyUpdaterCamera.return_value.getFirmwareVersion.return_value = (version, "")
        sony.SonySenserCamera.return_value = self.cam
        return sony, usb

    def test_backup_product_variants(self):
        for product in ("0080812147", "0080812110"):
            with self.subTest(product=product):
                sony, usb = self.usb_pair("DSC-RX1", product, "1.00")
                with app.backup_session(sony, usb) as cam:
                    self.assertIs(cam, self.cam)
                sony.SonyUpdaterCamera.return_value.getFirmwareVersion.assert_called_once()
                sony.SonySenserAuthDevice.return_value.stop.assert_called_once()

    def test_pmca_continuous_rx1_frames(self):
        # Real PMCA transfer loop against a synthetic USB stream, no USB I/O.
        import sys
        pmca = app.ROOT / "deps" / "Sony-PMCA-RE"
        if not (pmca / "pmca/usb/sony.py").is_file():
            self.skipTest("Requires local Sony-PMCA-RE source")
        with patch.object(sys, "path", [str(pmca), *sys.path]):
            from pmca.usb.sony import SonySenserCamera, SonySenserDevice
        driver = Mock()
        driver.getId.return_value = (0x054C, 0x0336)
        device = SonySenserDevice(driver)
        blocks = [bytes([i]) * 32768 for i in range(64)]
        frames = io.BytesIO()
        for idx in range(2):
            frames.write(device.SenserPacketHeader.pack(
                size=(2-idx)*app.MIB, pFunc=SonySenserCamera.SONY_PFUNC_FileControl,
                sequence=1, version=0, miconType=0, offsetType=0, response=1))
            frames.write(b"".join(blocks[32*idx:32*(idx+1)]))
        frames.seek(0)

        def read(size):
            self.assertIn(size, (12, 32768))
            part = frames.read(size)
            self.assertEqual(len(part), size)
            return part

        driver.read.side_effect = read
        target = io.BytesIO()
        app.read_application(SonySenserCamera(device), target)
        self.assertEqual(device.SenserMinSize, 512)
        self.assertEqual(target.getvalue(), b"".join(blocks))

    def test_transfer_setting_restored_on_failure(self):
        cam = Mock()
        cam.dev.driver.getId.return_value = (0x054C, 0x0336)
        cam.dev.SenserMinSize = 512
        cam.dev.SenserChunkSize = 32768
        cam.readFile.side_effect = OSError("USB")
        with self.assertRaises(OSError):
            app.read_application(cam, io.BytesIO())
        self.assertEqual(cam.dev.SenserMinSize, 512)

    def test_rejected_before_service_and_output(self):
        for model, product, version in (("DSC-RX1R", "0080812147", "1.00"),
                                        ("DSC-RX1", "0000000000", "1.00"),
                                        ("DSC-RX1", "0080812147", "1.01")):
            with self.subTest(model=model, product=product, version=version):
                sony, usb = self.usb_pair(model, product, version)
                with self.assertRaises(ValueError):
                    app.backup(app.backup_session(sony, usb), self.root)
                sony.SonySenserAuthDevice.assert_not_called()
                self.cam.readFile.assert_not_called()
                self.assertEqual(list(self.root.iterdir()), [])

    def test_complete_with_session(self):
        files = {"usr/lib/" + n: HEADER if n.endswith(".so") else b"keys" for n in NAMES}
        data = build_tpzl(build_ext2(files))
        self.send(data)
        original = self.cam.readFile.side_effect

        def padded(path, sink):
            original(path, sink)
            remaining = app.REFERENCE - len(data)
            block = bytes(app.MIB)
            while remaining > 0:
                remaining -= sink.write(block[:remaining])

        self.cam.readFile.side_effect = padded
        sony, usb, upstream = Mock(), Mock(), Mock()
        usb.MscContext.return_value.listDevices.return_value = [Mock(idProduct=0x052C)]
        usb.VendorSpecificContext.return_value.listDevices.side_effect = [[], [Mock()]]
        sony.SonySenserCamera.return_value = self.cam
        switch, session = Mock(), Mock()
        sony.SonySenserAuthDevice.side_effect = [switch, session]
        collect = app.unpack.collect

        def offline(source, dest):
            session.stop.assert_called_once()
            return collect(source, dest)

        with patch.object(app.unpack, "collect", side_effect=offline):
            result = app.backup(app.rx1.camera_session(sony, usb, upstream), self.root)
        self.assertEqual(result, 0)
        self.cam.readFile.assert_called_once()
        upstream.check_rx1_0080812110.assert_called_once()
        upstream.ArmPgdWalker.assert_not_called()
        run, = self.root.iterdir()
        self.assertEqual((run / "application.img").stat().st_size, 99614720)
        self.assertFalse((run / "application.img.part").exists())
        report, = run.glob("rx1-*/report.json")
        items = json.loads(report.read_text(encoding="utf-8"))
        self.assertEqual(set(items), set(NAMES))
        self.assertTrue(all(item["status"] == "ok" for item in items.values()))
        self.assertIn("17/17", (run / "summary.txt").read_text(encoding="utf-8-sig"))

    def test_partial_and_repeat(self):
        self.send(build_tpzl(build_ext2({"usr/lib/libObj.so": HEADER})))
        for _ in range(2):
            self.assertEqual(app.backup(nullcontext(self.cam), self.root), 2)
        self.assertEqual(len(list(self.root.glob("*/application.img"))), 2)
        summary = next(self.root.glob("*/summary.txt")).read_text(encoding="utf-8-sig")
        self.assertIn("1/17", summary)
        self.assertIn("95 MiB", summary)
        self.assertIn("missing", summary)

    def test_disconnect(self):
        def fail(path, sink):
            sink.write(b"TPZL")
            raise OSError("USB")
        self.cam.readFile.side_effect = fail
        with self.assertRaises(OSError):
            app.backup(nullcontext(self.cam), self.root)
        self.assertEqual(len(list(self.root.glob("*/*.part"))), 1)
        self.assertFalse(list(self.root.rglob("*.img")))
        self.assertFalse(list(self.root.rglob("report.json")))

    def test_bad_image_retained(self):
        for data in (b"other", b"TPZL"):
            self.send(data)
            with self.assertRaises(ValueError):
                app.backup(nullcontext(self.cam), self.root)
        self.assertEqual(len(list(self.root.glob("*/*.img"))), 2)
        self.assertFalse(list(self.root.rglob("report.json")))

    def test_empty_and_oversize(self):
        with patch.object(app, "MAX_INPUT", 4):
            for data in (b"", b"12345"):
                self.send(data)
                with self.assertRaises(ValueError):
                    app.backup(nullcontext(self.cam), self.root)
        self.assertFalse(list(self.root.glob("*/*.img")))

    def test_absent_before_session(self):
        with patch.object(app.sys, "argv", ["backup_rx1.py"]), \
             patch.object(app.sys, "platform", "win32"), \
             patch.object(app, "dependencies", return_value=()), \
             patch.object(app.rx1, "single_instance", return_value=nullcontext()), \
             patch.object(app.rx1, "camera_presence", return_value="absent"), \
             patch.object(app, "backup_session") as session:
            with self.assertRaisesRegex(RuntimeError, "Camera not detected"):
                app.main()
            session.assert_not_called()


if __name__ == "__main__":
    unittest.main()
