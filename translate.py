# SPDX-License-Identifier: GPL-3.0-or-later
"""Translate English SRT cues with a local OPUS-MT model."""

import argparse
import json
import os
import re
from pathlib import Path

from dub import cues


def stamp(ms):
    minutes, ms = divmod(ms, 60000)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02}:{minutes:02}:{ms // 1000:02},{ms % 1000:03}"


def key(text):
    return " ".join(re.findall(r"\w+", text.casefold()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ["source", "model", "output"]:
        parser.add_argument(name, type=Path)
    parser.add_argument(
        "--phrases",
        type=Path,
        help="Reviewed whole sentences, English to Hungarian JSON",
    )
    a = parser.parse_args()
    phrases = (
        {
            key(k): v
            for k, v in json.loads(a.phrases.read_text(encoding="utf-8")).items()
        }
        if a.phrases
        else {}
    )
    os.environ["HF_HUB_OFFLINE"] = "1"
    import torch
    from transformers import MarianMTModel, MarianTokenizer

    torch.set_num_threads(min(4, torch.get_num_threads()))
    tokenizer = MarianTokenizer.from_pretrained(a.model, local_files_only=True)
    model = MarianMTModel.from_pretrained(
        a.model, local_files_only=True, weights_only=True
    ).eval()
    result = []
    for i, (start, end, text) in enumerate(
        cues(a.source.read_text(encoding="utf-8-sig")), 1
    ):
        inputs = tokenizer(text, return_tensors="pt")
        with torch.inference_mode():
            ids = model.generate(**inputs, max_new_tokens=256)
        if ids.shape[1] >= 257:
            raise ValueError(f"Split long cue {i}")
        hu = tokenizer.decode(ids[0], skip_special_tokens=True).strip()
        if key(text) in phrases:
            hu = phrases[key(text)]
            print(f"Applied reviewed phrase at cue {i}")
        if not hu:
            raise ValueError(f"Empty translation at cue {i}")
        result.append(f"{i}\n{stamp(start)} --> {stamp(end)}\n{hu}\n")
    with a.output.open("x", encoding="utf-8") as out:
        out.write("\n".join(result))


if __name__ == "__main__":
    main()
