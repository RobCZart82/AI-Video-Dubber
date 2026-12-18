# SPDX-License-Identifier: GPL-3.0-or-later
"""Check that the local OPUS runtime can translate before processing a video."""

import argparse
from pathlib import Path

from .translate import load_model


def check_translation(path):
    torch, tokenizer, model = load_model(path)
    inputs = tokenizer("The guitar has six strings.", return_tensors="pt")
    with torch.inference_mode():
        result = model.generate(**inputs, max_new_tokens=64)
    if result.shape[1] >= 65 or not tokenizer.decode(result[0], skip_special_tokens=True).strip():
        raise ValueError("The local translation model returned an incomplete or empty result")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    args = parser.parse_args()
    try:
        check_translation(args.model)
    except Exception as exc:
        parser.exit(1, f"Local translation check failed: {type(exc).__name__}: {exc}\n")
    print("Local translation model ready", flush=True)


if __name__ == "__main__":
    main()
