# SPDX-License-Identifier: GPL-3.0-or-later
"""Compare VAD intervals with a manually annotated speech reference."""
import argparse
import json
from pathlib import Path

from .dub import cues
from .translation_review import difference


def evaluate(reference, detected):
    """Measure interval recall and precision without reading or changing audio."""
    reference = [(start, end) for start, end, _ in reference]
    detected = [(start, end) for start, end, _ in detected]
    missed = difference(reference, detected)
    extra = difference(detected, reference)
    reference_ms = sum(end - start for start, end in reference)
    detected_ms = sum(end - start for start, end in detected)
    missed_ms = sum(end - start for start, end in missed)
    extra_ms = sum(end - start for start, end in extra)
    matched_ms = reference_ms - missed_ms
    recall = matched_ms / reference_ms if reference_ms else None
    precision = (detected_ms - extra_ms) / detected_ms if detected_ms else None
    f1 = (2 * recall * precision / (recall + precision)
          if recall is not None and precision is not None and recall + precision else None)
    return {
        "reference_speech_ms": reference_ms,
        "detected_speech_ms": detected_ms,
        "matched_speech_ms": matched_ms,
        "missed_speech_ms": missed_ms,
        "extra_detected_ms": extra_ms,
        "recall_percent": round(100 * recall, 3) if recall is not None else None,
        "precision_percent": round(100 * precision, 3) if precision is not None else None,
        "f1_percent": round(100 * f1, 3) if f1 is not None else None,
        "missed_intervals_ms": [list(interval) for interval in missed],
        "extra_intervals_ms": [list(interval) for interval in extra],
    }


def evaluate_files(reference_path, detected_path):
    reference = cues(Path(reference_path).read_text(encoding="utf-8-sig"))
    detected = cues(Path(detected_path).read_text(encoding="utf-8-sig"))
    return evaluate(reference, detected)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path, help="Manually annotated speech intervals")
    parser.add_argument("detected", type=Path, help="SRT produced by detect-speech")
    args = parser.parse_args()
    try:
        report = evaluate_files(args.reference, args.detected)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"VAD evaluation failed: {exc}\n")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
