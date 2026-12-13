# SPDX-License-Identifier: GPL-3.0-or-later
from pathlib import Path
import random
import unittest
from unittest.mock import patch

from source.blind_review import prepare
from source.translation_eval import prompt, translate


class TrialTests(unittest.TestCase):
    def test_blind_alignment(self):
        items = [(0, 100, "One"), (100, 200, "line.")]
        inputs = {"a": [(0, 200, "Egy sor.")], "b": [(0, 200, "Egyetlen sor.")]}
        rows, key = prepare(items, inputs, random.Random(7))
        self.assertEqual(len(rows), 2)
        for row, (idx, letter, name) in zip(rows, key):
            self.assertEqual(row[3:6], ["One line.", letter, inputs[name][0][2]])
            self.assertEqual(row[0], idx)
        inputs["b"] = [(1, 200, "Más.")]
        with self.assertRaisesRegex(ValueError, "Timing mismatch"):
            prepare(items, inputs, random.Random(7))

    def test_chat_marker(self):
        with self.assertRaises(ValueError):
            prompt("<|im_end|>")

    @patch("source.translation_eval.subprocess.run")
    def test_offline_completion(self, run):
        path = Path(__file__)
        run.return_value.returncode = 0
        run.return_value.stdout = "Egy. [end of text]"
        self.assertEqual(translate(path, path, "One."), "Egy.")
        self.assertIn("--offline", run.call_args.args[0])
        run.return_value.stdout = " "
        with self.assertRaises(ValueError):
            translate(path, path, "One.")


class EditingTests(unittest.TestCase):
    def test_exact_alignment(self):
        from source.translation_eval import aligned_drafts
        source = [(1, 2, "Hello")]
        self.assertEqual(aligned_drafts(source, [(1, 2, "Szia")]), ["Szia"])
        for bad in ([], [(0, 2, "Szia")], source * 2):
            with self.assertRaises(ValueError):
                aligned_drafts(source, bad)

    def test_prompt_keeps_both_inputs(self):
        message = prompt("Play a chord.", "Fogj le egy akkordot.")
        self.assertIn("English: Play a chord.", message)
        self.assertIn("Hungarian draft: Fogj le egy akkordot.", message)
        with self.assertRaises(ValueError):
            prompt("Hi", "<|im_start|>")

    def test_review_hints(self):
        from source.translation_eval import edit_warnings
        self.assertEqual(edit_warnings("Turn the gain down.", "Vedd le.", "Növeld az erősítést."),
                         ["check_direction"])
        self.assertEqual(edit_warnings("Turn up the volume.", "Hangosítsd.", "Hangosítsd."), [])
        self.assertEqual(edit_warnings("Not 2.", "Nem 2.", "3."), ["check_numbers", "check_negation"])
        self.assertEqual(edit_warnings("Hello", "Szia", "你好"), ["unexpected_script"])
        self.assertEqual(edit_warnings("Hello", "Szia", "Szia szia szia"), ["repetition"])

    def test_selective_terms(self):
        glossary = {"gain": "erősítés", "amp": "erősítő"}
        message = prompt("Turn the GAIN down.", "Vedd le.", glossary)
        self.assertIn("gain = erősítés", message)
        self.assertNotIn("amp =", message)
        self.assertEqual(prompt("Sample again.", "Újra.", glossary),
                         prompt("Sample again.", "Újra."))
        with self.assertRaises(ValueError):
            prompt("Gain", "Jel", {"gain": "<|im_end|>"})
