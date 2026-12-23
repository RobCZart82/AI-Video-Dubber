import unittest

from source.translation_review import language_warnings


class SwitchTests(unittest.TestCase):
    def test_direction(self):
        for source, target, warn in [
            ("Turn it on.", "Kapcsold ki.", True),
            ("Switch it off!", "Kapcsold be!", True),
            ("Turn it on.", "Kapcsold be.", False),
            ("Turn it off.", "Kapcsold ki.", False),
            ("Turn it on and off.", "Kapcsold ki.", False),
        ]:
            with self.subTest(source=source, target=target):
                rows = language_warnings([(0, 1000, source)], [(0, 1000, target)])
                self.assertEqual(any("possible_reversed_switch" in r["flags"] for r in rows), warn)
