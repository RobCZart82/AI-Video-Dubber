# SPDX-License-Identifier: GPL-3.0-or-later
"""Measure reviewed subtitle checks and JSON export without media or models."""
import argparse
import json
from pathlib import Path
import tempfile
from time import perf_counter

from .pipeline import check_short, save_script
from .speech_mask import stamp


def measure(count):
    if count < 1:
        raise ValueError("Expected at least one cue")
    script = []
    lines = []
    for i in range(count):
        start = i * 2000
        lines.append(f"{stamp(start)} --> {stamp(start + 2000)}\n")
        script.append({"start_ms": start, "end_ms": start + 2000, "spoken": "2 dB."})

    def subtitles(text):
        return "\n\n".join(line + text for line in lines)

    source = subtitles("Set the gain to 12 dB.")
    target = subtitles("Állítsd az erősítést 12 dB-re.")
    short = subtitles("2 dB.")
    warnings = []
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "report.json"
        start = perf_counter()
        check_short(source, target, short, warnings.append)
        checked = perf_counter()
        save_script(path, {"script": script, "details": []}, source, target)
        saved = perf_counter()
        rows = json.loads(path.read_text(encoding="utf-8"))
    return {"cues": count, "duration_seconds": count * 2, "warnings": len(warnings),
            "rows": len(rows), "check_seconds": checked - start, "report_seconds": saved - checked}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cues", type=int, default=1800)
    print(json.dumps(measure(parser.parse_args().cues)))
