# SPDX-License-Identifier: GPL-3.0-or-later
import csv
from pathlib import Path
import random
import tempfile
import unittest

from source.blind_review import prepare, write_review
from source.translation_review_scores import critical_errors, summarize


class TranslationReviewScoresTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.folder = self.root / "review"
        self.key = self.root / "answer.csv"
        source = [(0, 1000, "Do not move."), (2000, 3000, "Move two.")]
        translations = {"one.srt": [(0, 1000, "Ne mozgasd."), (2000, 3000, "Mozgass kettőt.")],
                        "two.srt": [(0, 1000, "Mozgasd."), (2000, 3000, "Mozgass hármat.")]}
        rows, key = prepare(source, translations, random.Random(7))
        write_review(self.folder, self.key, rows, key)
        self.review = self.folder / "review.csv"
        with self.review.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            self.fields, self.rows = reader.fieldnames, list(reader)
        with self.key.open(encoding="utf-8-sig", newline="") as stream:
            self.mapping = {(row["id"], row["option"]): row["file"] for row in csv.DictReader(stream)}

    def save_review(self):
        with self.review.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, self.fields)
            writer.writeheader()
            writer.writerows(self.rows)

    def complete(self):
        for row in self.rows:
            candidate = self.mapping[(row["id"], row["option"])]
            row.update(meaning="5" if candidate == "one.srt" else "2", naturalness="4",
                       critical_errors="none" if candidate == "one.srt" else "negation|number", notes="")
        self.save_review()

    def test_blind_round_trip_and_separate_critical_counts(self):
        self.assertFalse((self.folder / "key.csv").exists())
        self.complete()
        result = summarize(self.review, self.key)
        self.assertEqual(result["paired_items"], 2)
        self.assertEqual(result["candidates"]["one.srt"]["critical_items"], 0)
        other = result["candidates"]["two.srt"]
        self.assertEqual(other["mean_meaning"], 2)
        self.assertEqual(other["critical_items"], 2)
        self.assertEqual(other["critical_by_type"]["negation"], 2)
        self.assertEqual(other["critical_cases"][0]["errors"], ["negation", "number"])

    def test_incomplete_duplicate_and_invalid_scores_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "scores"):
            summarize(self.review, self.key)
        self.complete()
        self.rows[0]["meaning"] = "6"
        self.save_review()
        with self.assertRaisesRegex(ValueError, "scores"):
            summarize(self.review, self.key)
        self.complete()
        self.rows.append(self.rows[0].copy())
        self.save_review()
        with self.assertRaisesRegex(ValueError, "duplicate"):
            summarize(self.review, self.key)
        self.rows.pop()
        self.rows.pop()
        self.save_review()
        with self.assertRaisesRegex(ValueError, "every entry"):
            summarize(self.review, self.key)

    def test_categories_and_notes(self):
        self.assertEqual(critical_errors("nincs", ""), [])
        self.assertEqual(critical_errors("direction | omission", ""), ["direction", "omission"])
        for value in ("", "none|number", "number|number", "unknown", "other"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                critical_errors(value, "")
        self.assertEqual(critical_errors("other", "Changed meaning"), ["other"])

    def test_output_is_not_overwritten(self):
        before = self.key.read_bytes()
        with self.assertRaises(ValueError):
            write_review(self.folder, self.key, [], [])
        self.assertEqual(before, self.key.read_bytes())
        with self.assertRaises(ValueError):
            write_review(self.root / "new", self.key, [], [])
        self.assertFalse((self.root / "new").exists())
