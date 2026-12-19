# SPDX-License-Identifier: GPL-3.0-or-later
"""Measure digital silence outside speech and protected intervals, without retiming."""
import argparse
import json
from pathlib import Path
import wave

from .dub import read_intervals


def silence_windows(path, excluded):
    """Report complete silent 100 ms blocks with 300 ms reserved at each edge."""
    with wave.open(str(path), "rb") as audio:
        channels, width, rate, frames = audio.getparams()[:4]
        if channels not in (1, 2) or width != 2 or rate < 1000 or not frames:
            raise ValueError("Expected nonempty mono or stereo 16-bit PCM")
        duration = frames * 1000 // rate
        cursor = 0
        windows = []
        for start, end in sorted(excluded) + [(duration, duration)]:
            if start < 0 or end < start or end > duration:
                raise ValueError("Interval outside audio")
            # Round inward. Never include a partial block across a protected boundary.
            block = ((cursor + 99) // 100) * 100
            run = block
            for t in range(block, start - 99, 100):
                first = t * rate // 1000
                count = (t + 100) * rate // 1000 - first
                audio.setpos(first)
                pcm = audio.readframes(count)
                if len(pcm) != count * channels * width:
                    raise ValueError("Truncated PCM")
                if pcm != bytes(len(pcm)):
                    if t - run > 600:
                        windows.append((run + 300, t - 300))
                    run = t + 100
            stop = start // 100 * 100
            if stop - run > 600:
                windows.append((run + 300, stop - 300))
            cursor = max(cursor, end)
        return windows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audio", type=Path, help="Aligned original PCM WAV starting at zero")
    parser.add_argument("speech", type=Path, help="Speech mask SRT")
    parser.add_argument("--protected", type=Path, help="Additional protected SRT")
    args = parser.parse_args()
    masks = [args.speech] + ([args.protected] if args.protected else [])
    excluded = [(a, b) for mask in masks for a, b, _ in read_intervals(mask)]
    print(json.dumps({"digital_silence_ms": silence_windows(args.audio, excluded)}))


if __name__ == "__main__":
    main()
