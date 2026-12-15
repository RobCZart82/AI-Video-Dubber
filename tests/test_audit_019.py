# SPDX-License-Identifier: GPL-3.0-or-later
import unittest

from source.translate import key
from source.translation_review import numeric_warnings
from source.translation_units import translate_window


class SymbolTests(unittest.TestCase):
    def test_distinct_meanings(self):
        for left, right in [("C#", "C"), ("B♭", "B"), ("5%", "5"), ("1/2", "1 2"),
                            ("x ≥ 5", "x ≤ 5"), ("10+3", "10-3"), ("±6", "6")]:
            with self.subTest(left=left):
                self.assertNotEqual(key(left), key(right))
                self.assertTrue(numeric_warnings([(0, 100, left)], [(0, 100, right)]))

    def test_note_override(self):
        self.assertEqual(key("C♯"), key("C#"))
        self.assertEqual(translate_window("Play C.", lambda _: "C", {key("Play C#."): "cisz"},
                                          key, lambda _, hu: hu), "C")
