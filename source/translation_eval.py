# SPDX-License-Identifier: GPL-3.0-or-later
"""Run an optional offline Qwen3 translation trial outside the dubbing pipeline."""
import argparse
from pathlib import Path
import subprocess
import time

from .dub import cues
from .translate import group_cues, stamp


def prompt(text):
    if "<|" in text:
        raise ValueError("Unexpected chat marker")
    return ("<|im_start|>system\nTranslate English speech into natural spoken Hungarian. "
            "Preserve meaning, negation, numbers, units and names. Output only the translation."
            "<|im_end|>\n<|im_start|>user\n" + text +
            "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n")


def translate(binary, model, text):
    result = subprocess.run([
        str(binary.resolve(strict=True)), "--offline", "--device", "none", "-ngl", "0", "-t", "4", "-m", str(model.resolve(strict=True)),
        "--no-conversation", "--no-display-prompt", "--no-warmup", "-c", "2048",
        "-n", "160", "--temp", "0", "--seed", "42", "-p", prompt(text)
    ], capture_output=True, encoding="utf-8", timeout=180)
    if result.returncode:
        raise RuntimeError(result.stderr[-800:])
    output = result.stdout.strip().removesuffix("[end of text]").strip()
    if not output or "<|" in output or "<think>" in output:
        raise ValueError("Invalid completion")
    return " ".join(output.split())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "model", "source", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose an unused output path")
    items = group_cues(cues(args.source.read_text(encoding="utf-8-sig")))
    rows = []
    for i, (start, end, text) in enumerate(items, 1):
        before = time.monotonic()
        hu = translate(args.binary, args.model, text)
        print(f"{i}: {time.monotonic()-before:.2f} s", flush=True)
        rows.append(f"{i}\n{stamp(start)} --> {stamp(end)}\n{hu}\n")
    with args.output.open("x", encoding="utf-8") as out:
        out.write("\n".join(rows))


if __name__ == "__main__":
    main()
