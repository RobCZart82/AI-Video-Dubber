# SPDX-License-Identifier: GPL-3.0-or-later
"""Run an optional offline Qwen3 translation trial outside the dubbing pipeline."""
import argparse
import json
import re
from pathlib import Path
import subprocess
import time

from .dub import cues
from .sentence_context import neighbours
from .translate import group_cues, stamp


def aligned_drafts(items, drafts):
    if [(a, b) for a, b, _ in items] != [(a, b) for a, b, _ in drafts]:
        raise ValueError("Draft must match grouped English timestamps exactly")
    return [text for _, _, text in drafts]


def prompt(text, draft=None, glossary=None, context=None):
    if glossary:
        hints = [f"{term} = {value}" for term, value in glossary.items()
                 if re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", text, re.I)]
        if hints:
            text += "\nAudio terminology to use: " + ", ".join(hints)
    if draft is not None:
        text = f"English: {text}\nHungarian draft: {draft}"
    if context:
        lines = [f"{label}: {line}" for label, line in context.items()]
        text = "\n".join(lines) + "\nTarget: " + text
    if "<|" in text:
        raise ValueError("Unexpected chat marker")
    task = ("Translate English speech into natural spoken Hungarian. " if draft is None else
            "Edit the Hungarian draft against the English original for spoken dubbing. "
            "Fix mistranslations and unnatural wording. Keep correct text unchanged. "
            "Do not explain or add facts. ")
    if context:
        task += "Use Previous and Next only for meaning. Translate only Target. "
    return ("<|im_start|>system\n" + task +
            "Preserve meaning, negation, numbers, units and names. Output only the translation."
            "<|im_end|>\n<|im_start|>user\n" + text +
            "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n")


def translate(binary, model, text, draft=None, glossary=None, context=None):
    result = subprocess.run([
        str(binary.resolve(strict=True)), "--offline", "--device", "none", "-ngl", "0", "-t", "4", "-m", str(model.resolve(strict=True)),
        "--no-conversation", "--no-display-prompt", "--no-warmup", "-c", "2048",
        "-n", "160", "--temp", "0", "--seed", "42", "-p", prompt(text, draft, glossary, context)
    ], capture_output=True, encoding="utf-8", timeout=180)
    if result.returncode:
        raise RuntimeError(result.stderr[-800:])
    output = result.stdout.strip().removesuffix("[end of text]").strip()
    if not output or "<|" in output or "<think>" in output:
        raise ValueError("Invalid completion")
    return " ".join(output.split())


def edit_warnings(source, draft, edited):
    """Review hints only. Never accept or modify a model response automatically."""
    from .translation_review import number_tokens
    flags = []
    if number_tokens(source) != number_tokens(edited):
        flags.append("check_numbers")
    if len(draft.split()) >= 5 and len(edited.split()) * 2 < len(draft.split()):
        flags.append("possible_omission")
    if re.search(r"[\u3400-\u9fff]", edited) and not re.search(r"[\u3400-\u9fff]", source + draft):
        flags.append("unexpected_script")
    if re.search(r"\b(\w+)(?:\s+\1){2,}\b", edited, re.I):
        flags.append("repetition")
    negative = r"\b(?:nem|ne|sem|se|nincs|sincs|soha)\b"
    if bool(re.search(negative, draft, re.I)) != bool(re.search(negative, edited, re.I)):
        flags.append("check_negation")
    direction = re.match(r"turn (?:the gain |the volume )?(up|down)\b", source, re.I)
    if direction:
        opposite = (r"\b(?:növeld|emeld|növelj|hangosítsd)\b" if direction[1].lower() == "down"
                    else r"\b(?:csökkentsd|halkítsd|mérsékeld)\b")
        if re.search(opposite, edited, re.I):
            flags.append("check_direction")
    return flags


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "model", "source", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--draft", type=Path, help="Aligned Hungarian SRT for bilingual editing")
    parser.add_argument("--terms", type=Path, help="Optional trusted English to Hungarian JSON glossary")
    parser.add_argument("--context", action="store_true", help="Supply adjacent English cues as context only")
    args = parser.parse_args()
    glossary = None
    if args.terms:
        glossary = json.loads(args.terms.read_text(encoding="utf-8-sig"))
        if not isinstance(glossary, dict) or not all(
                isinstance(value, str) and value.strip() and key.strip()
                for key, value in glossary.items()):
            parser.error("Expected nonempty term and translation strings")
    if args.output.exists():
        parser.error("Choose an unused output path")
    items = group_cues(cues(args.source.read_text(encoding="utf-8-sig")))
    drafts = ([None] * len(items) if args.draft is None else
              aligned_drafts(items, cues(args.draft.read_text(encoding="utf-8-sig"))))
    rows = []
    for i, (start, end, text) in enumerate(items, 1):
        before = time.monotonic()
        context = neighbours(items, i-1) if args.context else None
        hu = translate(args.binary, args.model, text, drafts[i-1], glossary, context)
        if args.draft is not None:
            flags = edit_warnings(text, drafts[i-1], hu)
            if flags:
                print(f"{stamp(start)} review: {', '.join(flags)}", flush=True)
        print(f"{i}: {time.monotonic()-before:.2f} s", flush=True)
        rows.append(f"{i}\n{stamp(start)} --> {stamp(end)}\n{hu}\n")
    with args.output.open("x", encoding="utf-8") as out:
        out.write("\n".join(rows))


if __name__ == "__main__":
    main()
