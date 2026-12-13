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
        from source.simple import QApplication, SimpleWindow
        app = QApplication.instance() or QApplication([])
        window = SimpleWindow(preview=True)
        window.video = Path("example.mp4")
        for lang in ("hu", "en"):
            window.lang = lang
            window.refresh()
            self.assertFalse(window.start.isEnabled())
            self.assertIn("Imre", window.setup_button.text())
        with patch("source.simple.QFileDialog.getOpenFileName", return_value=("", "")):
            window.setup_button.click()
        self.assertEqual(window.state, "ready")
        window.close()

    @unittest.skipUnless(importlib.util.find_spec("PySide6"), "Qt unavailable")
    def test_sample_survives_video_selection(self):
        from source.simple import QApplication, SimpleWindow
        app = QApplication.instance() or QApplication([])
        window = SimpleWindow(preview=True, runtime={"assets": "example"})
        window.show()
        window.sample = Path("sample.wav")
        with patch("source.simple.QFileDialog.getOpenFileName", return_value=("demo.mp4", "")):
            window.choose_video()
        self.assertTrue(window.start.isEnabled())
        self.assertTrue(window.sample_button.isVisible())
        self.assertEqual(window.sample, Path("sample.wav"))
        self.assertIsNone(window.output)
        window.close()
