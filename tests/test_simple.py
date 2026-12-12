# SPDX-License-Identifier: GPL-3.0-or-later
import tempfile
import unittest
from pathlib import Path

try:
    from PySide6.QtCore import QSettings
    from PySide6.QtWidgets import QApplication
    from source.simple import SimpleWindow
except ImportError:
    SimpleWindow = None


@unittest.skipIf(SimpleWindow is None, "Qt unavailable")
class SimpleTests(unittest.TestCase):
    def test_language_and_state(self):
        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as folder:
            settings = QSettings(str(Path(folder) / "settings.ini"), QSettings.Format.IniFormat)
            settings.setValue("language", "hu")
            window = SimpleWindow(settings)
            self.assertEqual(Path(window.process.workingDirectory()), Path(__file__).resolve().parents[1])
            self.assertEqual(window.start.text(), "Videó szinkronizálása…")
            self.assertFalse(window.start.isEnabled())
            window.video = Path("example.mp4")
            window.lang = "en"
            window.refresh()
            self.assertEqual(window.choose.text(), "example.mp4")
            self.assertTrue(window.start.isEnabled())
            window.state = "running"
            window.refresh()
            self.assertFalse(window.start.isEnabled())
            self.assertFalse(window.gear.isEnabled())
            window.consume_output("AVD_STA")
            window.consume_output("GE 1/6\r\nnoise\nAVD_STAGE 3/6\n")
            self.assertEqual(window.stage, 1)
            self.assertEqual(window.progress.value(), 0)
            window.consume_output("AVD_STAGE 2/6\n")
            self.assertEqual(window.progress.value(), 1)
            self.assertIn("Translating", window.status.text())
            window.lang = "hu"
            window.refresh()
            self.assertIn("Fordítás", window.status.text())
            window.state = "preparing"
            window.refresh()
            self.assertFalse(window.start.isEnabled())
            self.assertFalse(window.setup_button.isEnabled())
            self.assertEqual(window.progress.maximum(), 0)
            from PySide6.QtCore import QProcess
            window.finished(0, QProcess.ExitStatus.NormalExit)
            self.assertEqual(window.state, "models_ready")
            self.assertTrue(window.setup_button.isEnabled())
            window.state = "failed"
            window.refresh()
            self.assertTrue(window.start.isEnabled())
            self.assertFalse(window.open_button.isEnabled())
            window.close()
