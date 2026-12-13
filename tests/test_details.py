# SPDX-License-Identifier: GPL-3.0-or-later
import unittest
from importlib.util import find_spec


@unittest.skipUnless(find_spec("PySide6"), "Qt unavailable")
class DetailsTests(unittest.TestCase):
    def test_restore_geometry(self):
        from source.simple import QApplication, SimpleWindow
        app = QApplication.instance() or QApplication([])
        for lang in ("hu", "en"):
            window = SimpleWindow(preview=True)
            window.lang = lang
            window.refresh()
            window.show()
            app.processEvents()
            window.resize(window.width() + 40, window.height() + 16)
            app.processEvents()
            before = window.size()
            positions = [b.y() for b in (window.choose, window.start, window.details_button)]
            for _ in range(3):
                window.details_button.click()
                app.processEvents()
                self.assertTrue(window.log.isVisible())
                self.assertGreater(window.height(), before.height())
                window.details_button.click()
                app.processEvents()
                self.assertFalse(window.log.isVisible())
                self.assertEqual(window.size(), before)
                self.assertEqual([b.y() for b in (window.choose, window.start, window.details_button)], positions)
            window.close()
