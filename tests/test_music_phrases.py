# SPDX-License-Identifier: GPL-3.0-or-later
import unittest

from source.music_phrases import music_context, music_phrase, clarify_music_terms
from source.translate import key
from source.translation_units import translate_window


class MusicTests(unittest.TestCase):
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
