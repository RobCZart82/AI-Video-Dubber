# SPDX-License-Identifier: GPL-3.0-or-later
import unittest

from source.music_phrases import music_context, music_phrase, clarify_music_terms
from source.translate import key
from source.translation_units import translate_window


class MusicTests(unittest.TestCase):
    def test_pickup_commands_and_review(self):
        from source.translation_review import language_warnings
        for en, hu in (("neck", "nyaki"), ("middle", "középső"), ("bridge", "hídi")):
            source = [(100, 800, f"Switch to the {en} pickup.")]
            self.assertTrue(music_context(source, 0))
            phrase = music_phrase(source[0][2], True)
            self.assertEqual(phrase, f"Válts a {hu} hangszedőre!")
            self.assertFalse(list(language_warnings(source, [(100, 800, phrase)])))
            self.assertEqual(music_phrase(f"Use the {en} pickup!", True), f"Használd a {hu} hangszedőt!")
            for pos in ("nyaki", "középső", "hídi"):
                target = [(100, 800, f"Válaszd a {pos} hangszedőt!")]
                rows = list(language_warnings(source, target))
                self.assertEqual(rows, [] if pos == hu else [
                    {"interval_ms": [100, 800], "flags": ["possible_wrong_pickup_position"]}])

    def test_levels_and_limits(self):
        from source.translation_review import language_warnings
        for control, obj in (("volume", "a hangerőt"), ("gain", "az erősítést")):
            for direction, hu in (("up", "fel"), ("down", "le")):
                for text in (f"Turn {direction} the {control}.", f"Turn the {control} {direction}!"):
                    phrase = music_phrase(text, True)
                    self.assertEqual(phrase, f"Tekerd {hu} {obj}!")
                    self.assertFalse(list(language_warnings([(0, 900, text)], [(0, 900, phrase)])))
                    self.assertIsNone(music_phrase(text, False))
        for text in ("Turn the gain up by 3 dB.", "Don't turn down the volume.",
                     "Use the neck pickup?", "Select the bridge pickup and play.",
                     "— Use the bridge pickup.", "Turn up the volume on channel 2."):
            self.assertIsNone(music_phrase(text, True))
        text = "Select the bridge pickup."
        self.assertEqual(translate_window(text, lambda x: music_phrase(x, True),
                         {key(text): "Kézi változat."}, key, lambda a, b: b), "Kézi változat.")

    def test_neighbour_for_accompaniment(self):
        text = "So you’re accompanying yourself."
        items = [(0, 1000, "Play a chord."), (1900, 2900, text)]
        self.assertEqual(music_phrase(text, music_context(items, 1)), "Így saját magadat kíséred.")
        self.assertTrue(music_context([(0, 500, text), (800, 900, "On piano.")], 0))
        for words in ("In a taxi.", "— Play a chord.", "[piano]"):
            self.assertFalse(music_context([(0, 500, words), items[1]], 1))
        self.assertFalse(music_context([items[0], (5000, 6000, text)], 1))
        self.assertIsNone(music_phrase(text, False))

    def test_barrelhouse(self):
        for style in ("barrel house", "barrel-house", "barrelhouse"):
            self.assertEqual(music_phrase(style + " piano player or something.", True),
                             "Mint egy blueszongorista vagy valami hasonló.")
            self.assertEqual(clarify_music_terms("He plays " + style + " piano."),
                             "He plays blues piano.")
        for text in ("Barrel house rules.", "A barrel of oil.", "House piano."):
            self.assertEqual(clarify_music_terms(text), text)
            self.assertIsNone(music_phrase(text, True))

    def test_manual_override(self):
        text = "A barrelhouse pianist."
        self.assertEqual(translate_window(text, lambda x: music_phrase(x, True),
                                          {key(text): "Saját változat."}, key, lambda x, y: y),
                         "Saját változat.")
