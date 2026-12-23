# SPDX-License-Identifier: GPL-3.0-or-later
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from source.voice_preview import generate


class PreviewTests(unittest.TestCase):
    def test_bad_model_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            model = Path(d) / "model.onnx"
            model.write_bytes(b"bad")
            with self.assertRaises(ValueError):
                generate(model, Path(d) / "test.wav")
            self.assertFalse((Path(d) / "test.wav").exists())

    @unittest.skipUnless(importlib.util.find_spec("PySide6"), "Qt unavailable")
    def test_preview_controls(self):
        from source.simple import QApplication, QSettings, SimpleWindow
        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as folder:
            settings = QSettings(str(Path(folder) / "test.ini"), QSettings.Format.IniFormat)
            window = SimpleWindow(settings=settings, preview=True, model_root=Path(folder))
            window.source_edit.setText("example.mp4")
            for lang in ("hu", "en"):
                window.lang = lang
                window.refresh()
                self.assertFalse(window.start.isEnabled())
                self.assertFalse(window.setup_button.isHidden())
                self.assertIn("Imre", window.voice_action.text())
                window.voice_action.trigger()
                self.assertEqual(window.voice_dialog.windowTitle(), window.voice_action.text())
                window.voice_dialog.reject()
            with patch("source.simple.QFileDialog.getOpenFileName", return_value=("", "")):
                window.voice_action.trigger()
                window.voice_dialog.create.click()
                window.voice_dialog.reject()
            self.assertEqual(window.state, "ready")
            window.close()

            connected = SimpleWindow(settings=settings, preview=True, runtime={"assets": "example"},
                                     model_root=Path(folder))
            self.assertTrue(connected.setup_button.isHidden())
            connected.close()

    @unittest.skipUnless(importlib.util.find_spec("PySide6"), "Qt unavailable")
    def test_sample_survives_video_selection(self):
        from source.simple import QApplication, SimpleWindow
        app = QApplication.instance() or QApplication([])
        window = SimpleWindow(preview=True, runtime={"assets": "example"})
        window.show()
        window.voice_action.trigger()
        dialog = window.voice_dialog
        self.assertFalse(dialog.listen.isEnabled())
        dialog.sample = Path("sample.wav")
        dialog.reject()
        with patch("source.simple.QFileDialog.getOpenFileName", return_value=("demo.mp4", "")):
            window.choose_video()
        self.assertTrue(window.start.isEnabled())
        window.voice_action.trigger()
        self.assertIs(dialog, window.voice_dialog)
        self.assertFalse(dialog.listen.isEnabled())
        dialog.reject()
        self.assertEqual(dialog.sample, Path("sample.wav"))
        self.assertIsNone(window.output)
        window.close()

    @unittest.skipUnless(importlib.util.find_spec("PySide6"), "Qt unavailable")
    def test_voice_does_not_replace_finished_video(self):
        from source.simple import QApplication, SimpleWindow, QProcess
        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            window = SimpleWindow(preview=True, runtime={"assets": folder})
            model = root / "imre/hu_HU-imre-medium.onnx"
            model.parent.mkdir()
            model.touch()
            window.source_edit.setText("demo.mp4")
            window.output = root / "result.mp4"
            window.state = "done"
            window.log.setPlainText("video log")
            window.refresh()
            window.voice_action.trigger()
            dialog = window.voice_dialog
            sample = root / "voice.wav"
            with patch("source.simple.QFileDialog.getSaveFileName", return_value=(str(sample), "")), \
                    patch.object(dialog.worker, "start") as launch:
                dialog.create.click()
                launch.assert_called_once()
                self.assertFalse(dialog.create.isEnabled())
                dialog.reject()
                self.assertTrue(dialog.isVisible())
                sample.touch()
                dialog.finished_sample(0, QProcess.ExitStatus.NormalExit)
                self.assertTrue(dialog.listen.isEnabled())
                with patch("source.simple.QMessageBox.warning") as warning:
                    dialog.create.click()
                    warning.assert_called_once()
                launch.assert_called_once()
            dialog.reject()
            self.assertEqual(window.output, root / "result.mp4")
            self.assertEqual(window.state, "done")
            self.assertEqual(window.log.toPlainText(), "video log")
            window.close()

    @unittest.skipUnless(importlib.util.find_spec("PySide6"), "Qt unavailable")
    def test_failed_voice_retry_cannot_reopen_stale_sample(self):
        from source.simple import QApplication, QProcess, SimpleWindow
        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            window = SimpleWindow(preview=True, runtime={"assets": folder})
            model = root / "imre/hu_HU-imre-medium.onnx"
            model.parent.mkdir()
            model.touch()
            window.voice_action.trigger()
            dialog = window.voice_dialog
            previous = root / "previous.wav"
            failed = root / "failed.wav"
            latest = root / "latest.wav"
            samples = [previous, failed, latest]
            with patch.object(dialog.worker, "start") as launch, \
                    patch("source.simple.QDesktopServices.openUrl", return_value=True) as open_url:
                for index, sample in enumerate(samples):
                    with patch("source.simple.QFileDialog.getSaveFileName",
                               return_value=(str(sample), "")):
                        dialog.create.click()
                    self.assertIsNone(dialog.sample)
                    self.assertFalse(dialog.listen.isEnabled())
                    launch.assert_called()
                    if index != 1:
                        sample.touch()
                        dialog.finished_sample(0, QProcess.ExitStatus.NormalExit)
                        self.assertEqual(dialog.sample, sample)
                        self.assertTrue(dialog.listen.isEnabled())
                    else:
                        dialog.finished_sample(1, QProcess.ExitStatus.NormalExit)
                        self.assertIsNone(dialog.sample)
                        self.assertFalse(dialog.listen.isEnabled())
                dialog.listen.click()
                open_url.assert_called_once()
                self.assertEqual(Path(open_url.call_args.args[0].toLocalFile()), latest)
            dialog.reject()
            window.close()
