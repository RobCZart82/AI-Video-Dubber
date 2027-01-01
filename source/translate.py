# SPDX-License-Identifier: GPL-3.0-or-later
"""Translate English SRT cues with a local OPUS-MT model."""

import argparse
import json
import os
import re
from pathlib import Path

from .dub import cues
from .numeric_text import NUMBER, SYMBOL, normalize_symbol
from .sentence_context import join_text


def stamp(ms):
    minutes, ms = divmod(ms, 60000)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02}:{minutes:02}:{ms // 1000:02},{ms % 1000:03}"


def key(text):
    tokens = re.findall(NUMBER + r"|\w+|\?|:(?=\s*\d)|" + SYMBOL, text.casefold())
    return " ".join(map(normalize_symbol, tokens))


def load_phrases(path):
    def index(pairs):
        result = {}
        for original, translation in pairs:
            normalized = key(original)
            if not normalized or normalized in result:
                raise ValueError(f"Empty or duplicate phrase key: {original!r}")
            if not isinstance(translation, str) or not translation.strip():
                raise ValueError(f"Invalid translation for {original!r}")
            result[normalized] = translation
        return result

    phrases = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=index)
    if not isinstance(phrases, dict):
        raise ValueError("Expected an object mapping phrases to translations")
    return phrases


def group_cues(items):
    """Join unfinished sentences only across exactly touching speech intervals.

    Never fill positive gaps, even short ones: the source mask remains unchanged.
    Bound merged units for translation context and narration timing.
    """
    groups = []
    for start, end, words in items:
        if groups:
            a, b, previous = groups[-1]
            if start == b and end - a <= 12000 and len(previous) + len(words) + 1 <= 240:
                joined = join_text(previous, words)
                if joined is not None:
                    groups[-1] = (a, end, joined)
                    continue
        groups.append((start, end, words))
    return groups


def load_model(path):
    """Load the local translation model used by both preflight and translation."""
    os.environ["HF_HUB_OFFLINE"] = "1"
    import torch
    from transformers import MarianMTModel, MarianTokenizer

    torch.set_num_threads(min(4, torch.get_num_threads()))
    tokenizer = MarianTokenizer.from_pretrained(path, local_files_only=True)
    model = MarianMTModel.from_pretrained(path, local_files_only=True, weights_only=True).eval()
    return torch, tokenizer, model


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ["source", "model", "output"]:
        parser.add_argument(name, type=Path)
    parser.add_argument(
        "--phrases",
        type=Path,
        help="Reviewed whole sentences, English to Hungarian JSON",
    )
    parser.add_argument("--group-cues", action="store_true",
                        help="Join touching unfinished sentence fragments")
    parser.add_argument("--technical-glossary", action="store_true",
                        help="Apply conservative source-aware guitar terminology")
    a = parser.parse_args()
    phrases = load_phrases(a.phrases) if a.phrases else {}
    torch, tokenizer, model = load_model(a.model)
    result = []
    items = cues(a.source.read_text(encoding="utf-8-sig"))
    from .technical_glossary import guitar_context, apply_technical_glossary, clarify_guitar_terms
    guitar = a.technical_glossary and guitar_context(items)
    if a.group_cues:
        grouped = group_cues(items)
        print(f"Translation sentence groups: {len(items)} -> {len(grouped)}")
        items = grouped
    from .translation_units import translate_window

    from .interview_phrases import interview_phrase

    from .music_phrases import music_context, music_phrase, clarify_music_terms

    def translate_unit(unit):
        phrase = music_phrase(unit, music) or interview_phrase(unit, audience)
        if phrase:
            return phrase
        if guitar:
            unit = clarify_guitar_terms(unit)
        inputs = tokenizer(clarify_music_terms(unit) if music else unit, return_tensors="pt")
        if inputs["input_ids"].shape[1] > model.config.max_position_embeddings:
            raise ValueError("Translation input exceeds model capacity")
        with torch.inference_mode():
            ids = model.generate(**inputs, max_new_tokens=256)
        if ids.shape[1] >= 257:
            raise ValueError("Translation output reached token limit")
        return tokenizer.decode(ids[0], skip_special_tokens=True)

    def correct(unit, hu):
        return apply_technical_glossary(unit, hu, guitar) if guitar else hu

    for i, (start, end, text) in enumerate(items, 1):
        music = a.technical_glossary and music_context(items, i - 1)
        nearby = " ".join(line for begin, _, line in items[max(0, i-5):i]
                          if start - begin <= 40000)
        audience = bool(re.search(r"\b(?:you guys|hi everybody)\b", nearby, re.I))
        try:
            hu = translate_window(text, translate_unit, phrases, key, correct)
        except ValueError as exc:
            raise ValueError(f"Cue {i}: {exc}") from exc
        if not hu:
            raise ValueError(f"Empty translation at cue {i}")
        result.append(f"{i}\n{stamp(start)} --> {stamp(end)}\n{hu}\n")
    with a.output.open("x", encoding="utf-8") as out:
        out.write("\n".join(result))


if __name__ == "__main__":
    main()
