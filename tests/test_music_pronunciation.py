# SPDX-License-Identifier: GPL-3.0-or-later
import unittest

from source.dub import narration_text


class MusicPronunciation(unittest.TestCase):
    def test_artists_and_models(self):
        self.assertEqual(narration_text("Dire Straits, Les Paul-lal és Gibsonnal."),
                         "Dájör Sztrétsz, Lesz Póllal és Gibszonnal.")

    def test_titles(self):
        for title, expected in [
            ("Sultans of Swinget", "Száltönz ov Szvinget"),
            ("SULTANS  OF SWING-hez", "Száltönz ov Szvinghez"),
            ("Romeo and Julietet", "Rómeó end Dzsúlietet"),
            ("True Love Will Never Fade", "Trú Láv Vil Nevör Féjd"),
        ]:
            with self.subTest(title=title):
                self.assertEqual(narration_text(title), expected)

    def test_context(self):
        self.assertEqual(narration_text("National acélgitár, slide gitározás…"),
                         "Nesönöl acélgitár, szlájd gitározás.")
        other = "National Geographic, slide show, National Bank, vízi slide."
        self.assertEqual(narration_text(other), other)

    def test_genres(self):
        self.assertEqual(narration_text("jazzben, bluesban, blueszongorista"),
                         "dzsesszben, blúzban, blúzzongorista")

    def test_boundaries(self):
        other = "GibsonX, jazz.wav, /blues/, Gibson-xyz, jazz@example.org, bluescreen."
        self.assertEqual(narration_text(other), other)

    def test_artist_names_in_narration(self):
        for text, spoken in [
            ("Mark Knopfler", "Márk Nopfler"),
            ("MARK  KNOPFLER-rel", "Márk Nopflerrel"),
            ("Mark\nKnopflertől", "Márk Nopflertől"),
            ("Knopflernek és Knopflerről", "Nopflernek és Nopflerről"),
            ("Mark és Knopfler.", "Mark és Nopfler."),
        ]:
            with self.subTest(text=text):
                self.assertEqual(narration_text(text), spoken)

    def test_artist_name_boundaries(self):
        text = "Mark, Knopfler.wav /Knopfler/ Knopfler@example.com KnopflerX Knopfler-xyz"
        self.assertEqual(narration_text(text), text)
