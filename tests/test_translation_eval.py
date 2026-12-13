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
