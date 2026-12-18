# SPDX-License-Identifier: GPL-3.0-or-later
from contextlib import nullcontext
import unittest
from unittest.mock import Mock, patch

from source.translation_check import check_translation


class Generated:
    def __init__(self, length):
        self.shape = (1, length)

    def __getitem__(self, index):
        return index


class TranslationCheckTests(unittest.TestCase):
    def test_runs_the_local_model(self):
        torch, tokenizer, model = Mock(), Mock(), Mock()
        torch.inference_mode.return_value = nullcontext()
        tokenizer.return_value = {"input_ids": "tokens"}
        tokenizer.decode.return_value = "A gitárnak hat húrja van."
        model.generate.return_value = Generated(4)
        with patch("source.translation_check.load_model", return_value=(torch, tokenizer, model)) as load:
            check_translation("local-model")
        load.assert_called_once_with("local-model")
        tokenizer.assert_called_once_with("The guitar has six strings.", return_tensors="pt")
        model.generate.assert_called_once_with(input_ids="tokens", max_new_tokens=64)

    def test_empty_and_truncated_results_fail(self):
        for length, decoded in ((65, "text"), (4, "  ")):
            with self.subTest(length=length):
                torch, tokenizer, model = Mock(), Mock(), Mock()
                torch.inference_mode.return_value = nullcontext()
                tokenizer.return_value = {}
                tokenizer.decode.return_value = decoded
                model.generate.return_value = Generated(length)
                with patch("source.translation_check.load_model", return_value=(torch, tokenizer, model)):
                    with self.assertRaisesRegex(ValueError, "incomplete or empty"):
                        check_translation("local-model")
