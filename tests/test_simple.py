# SPDX-License-Identifier: GPL-3.0-or-later
import tempfile
import unittest
from pathlib import Path

try:
    from PySide6.QtCore import QSettings
    from PySide6.QtWidgets import QApplication
    from simple import SimpleWindow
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
            window.state = "failed"
            window.refresh()
            self.assertTrue(window.start.isEnabled())
            self.assertFalse(window.open_button.isEnabled())
            window.close()
