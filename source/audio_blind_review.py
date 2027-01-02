# SPDX-License-Identifier: GPL-3.0-or-later
"""Prepare randomized, aligned audio excerpts for a human A/B review."""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import random
import subprocess
import wave

from .dub import PCM_TIMELINE, cues


def digest(path):
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def inspect_audio(path, index, end_ms):
    if not path.is_file():
        raise ValueError(f"Missing media: {path}")
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
        capture_output=True, text=True, encoding="utf-8", errors="replace", check=True, timeout=30,
    )
    info = json.loads(result.stdout)
    stream = next((s for s in info["streams"] if s["index"] == index
                   and s.get("codec_type") == "audio"), None)
    if stream is None or stream.get("channels") not in (1, 2):
        raise ValueError(f"Choose a mono or stereo audio stream: {path}, index {index}")
    container = info.get("format", {})
    try:
        start = float(stream.get("start_time", container.get("start_time", 0)))
        duration = float(stream.get("duration", container.get("duration", 0)))
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Unknown audio timing: {path}") from exc
    if not math.isfinite(start) or abs(start) > 0.001:
        raise ValueError(f"Audio must start at zero: {path}")
    if not math.isfinite(duration) or duration * 1000 + 1 < end_ms:
        raise ValueError(f"Audio does not cover the requested excerpts: {path}")


def seconds(ms):
    return f"{ms // 1000}.{ms % 1000:03d}"


def extract(path, index, start, end, output):
    subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", "-n", "-ss", seconds(start), "-i", str(path),
         "-t", seconds(end - start), "-map", f"0:{index}",
         "-map_metadata", "-1", "-af", PCM_TIMELINE, "-ac", "2", "-ar", "48000", "-c:a", "pcm_s16le", str(output)],
        check=True, capture_output=True, timeout=60 + (end - start) / 1000,
    )
    with wave.open(str(output), "rb") as clip:
        if (clip.getnchannels(), clip.getsampwidth(), clip.getframerate()) != (2, 2, 48000):
            raise ValueError("Unexpected excerpt format")
        if abs(clip.getnframes() - (end - start) * 48) > 1:
            raise ValueError("Excerpt duration differs from the requested interval")


def prepare(windows, media, folder, key_path, rng=None):
    """media maps first, second and reference to (path, absolute stream index)."""
    if set(media) != {"first", "second", "reference"}:
        raise ValueError("Provide two candidates and a reference")
    intervals = [(start, end) for start, end, _ in windows]
    if not intervals or any(a < 0 or b <= a for a, b in intervals) or any(
            intervals[i][0] < intervals[i - 1][1] for i in range(1, len(intervals))):
        raise ValueError("Excerpts must be ordered and non-overlapping")
    folder, key_path = folder.resolve(), key_path.resolve()
    if key_path.is_relative_to(folder) or key_path.exists() or folder.exists():
        raise ValueError("Use a new listening folder and a new key outside it")
    paths = {name: (path.resolve(), index) for name, (path, index) in media.items()}
    for path, index in paths.values():
        inspect_audio(path, index, intervals[-1][1])
    hashes = {name: digest(path) for name, (path, _) in paths.items()}
    rng = rng or random.SystemRandom()
    folder.mkdir()
    key_created = False
    created = [folder / "review.csv", folder / "instructions.txt"]
    try:
        keys = []
        with (folder / "review.csv").open("x", encoding="utf-8-sig", newline="") as out:
            writer = csv.writer(out)
            writer.writerow(["clip", "start_ms", "end_ms", "A", "B", "reference",
                             "A_notes", "B_notes", "preference", "critical_issue"])
            for number, (start, end) in enumerate(intervals, 1):
                names = ["first", "second"]
                rng.shuffle(names)
                mapping = dict(zip("AB", names))
                keys.append({"clip": number, **mapping})
                files = [f"{number:03d}-{label}.wav" for label in ("A", "B", "reference")]
                for name, filename in zip((*names, "reference"), files):
                    path, index = paths[name]
                    destination = folder / filename
                    created.append(destination)
                    extract(path, index, start, end, destination)
                writer.writerow([number, start, end, *files, "", "", "", ""])
        (folder / "instructions.txt").write_text(
            "Listen to A and B at the same playback volume. Compare with the reference.\n"
            "Record notes, preference and critical issues in review.csv.\n\n"
            "Az A és B részletet azonos hangerővel hallgasd meg, majd vesd össze a referenciával.\n"
            "A megjegyzéseket, a választást és a súlyos hibákat a review.csv fájlba írd.\n",
            encoding="utf-8",
        )
        with key_path.open("x", encoding="utf-8") as out:
            key_created = True
            json.dump({"schema_version": 1, "input_sha256": hashes,
                       "stream_indices": {name: index for name, (_, index) in paths.items()},
                       "clips": keys},
                      out, indent=2)
            out.write("\n")
    except BaseException:
        if key_created:
            key_path.unlink(missing_ok=True)
        for path in created:
            path.unlink(missing_ok=True)
        try:
            folder.rmdir()
        except OSError:
            pass
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("windows", type=Path, help="SRT marking the excerpts")
    parser.add_argument("folder", type=Path, help="New folder to give the listener")
    parser.add_argument("--key", required=True, type=Path, help="New key file outside the folder")
    for name in ("first", "second", "reference"):
        parser.add_argument("--" + name, required=True, type=Path)
        parser.add_argument("--" + name + "-stream", required=True, type=int,
                            help="Absolute ffprobe audio stream index")
    args = parser.parse_args()
    try:
        windows = cues(args.windows.read_text(encoding="utf-8-sig"))
        media = {name: (getattr(args, name), getattr(args, name + "_stream"))
                 for name in ("first", "second", "reference")}
        prepare(windows, media, args.folder, args.key)
    except (OSError, ValueError, KeyError, subprocess.SubprocessError, wave.Error) as exc:
        parser.exit(1, f"Audio review preparation failed: {exc}\n")
    print("Listening folder and separate answer key created")


if __name__ == "__main__":
    main()
