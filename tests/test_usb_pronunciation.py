# SPDX-License-Identifier: GPL-3.0-or-later
import unittest

from source.dub import cues, narration_text
from source.pronunciation import hungarian_pronunciation


class UsbPronunciationTests(unittest.TestCase):
    def test_connector_letters_and_endings(self):
        for written, spoken in [
            ("USB", "ú es bé"), ("USB-C", "ú es bé cé"),
            ("USB-A", "ú es bé á"), ("USB-B", "ú es bé bé"),
            ("USB-n", "ú es bén"), ("USB-ről", "ú es béről"),
            ("USB-C-s", "ú es bé cés"), ("USB-C-vel", "ú es bé cével"),
            ("USB-A-ra", "ú es bé ára"), ("USB‑C‑n", "ú es bé cén"),
        ]:
            with self.subTest(written=written):
                self.assertEqual(hungarian_pronunciation(written), spoken)

    def test_subtitle_remains_unchanged(self):
        line = "USB-C-kábellel csatlakozik az USB-porthoz."
        items = cues("1\n00:00:00,000 --> 00:00:05,000\n" + line)
        self.assertEqual(narration_text(items[0][2]),
                         "ú es bé cé kábellel csatlakozik az ú es bé porthoz.")
        self.assertEqual(items[0][2], line)

    def test_identifiers_paths_and_unknown_compounds_are_untouched(self):
        text = (r"USB4 USB-C2 USB-D USB-C-X USB-123 USB-C.wav USB.zip "
                r"dev/USB-C usb USB_driver C:\USB\bin USB@example.org X-USB")
        self.assertEqual(hungarian_pronunciation(text), text)
