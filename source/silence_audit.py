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


def adjacent_capacity(path, speech, protected):
    """Measure contiguous silence without allocating a shared gap twice."""
    with wave.open(str(path), "rb") as audio:
        channels, width, rate, frames = audio.getparams()[:4]
        if channels not in (1, 2) or width != 2 or rate < 1000 or not frames:
            raise ValueError("Expected nonempty mono or stereo 16-bit PCM")
        duration = frames * 1000 // rate

        def capacity(edge, direction, boundary, cap):
            distance = min(cap + 300, direction * (boundary - edge))
            elapsed = 0
            while elapsed + 100 <= distance:
                a, b = sorted((edge + direction * elapsed, edge + direction * (elapsed + 100)))
                first = a * rate // 1000
                count = (b * rate + 999) // 1000 - first
                audio.setpos(first)
                pcm = audio.readframes(count)
                if len(pcm) != count * channels * width:
                    raise ValueError("Truncated PCM")
                if pcm != bytes(len(pcm)):
                    break
                elapsed += 100
            return max(0, elapsed - 300)

        if any(a < 0 or a >= b or b > duration for a, b in [*speech, *protected]):
            raise ValueError("Interval outside audio")
        result = []
        previous = 0
        for i, (start, end) in enumerate(speech):
            if start < previous:
                raise ValueError("Speech must be ordered and non-overlapping")
            left = previous
            right = speech[i + 1][0] if i + 1 < len(speech) else duration
            for a, b in protected:
                if b <= start:
                    left = max(left, b)
                elif a >= end:
                    right = min(right, a)
                else:
                    left, right = start, end
                    break
            before = capacity(start, -1, left, 2000)
            after = capacity(end, 1, right, 5000)
            if before or after:
                result.append({"cue": i + 1, "before_ms": before, "after_ms": after})
            previous = end + after
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audio", type=Path, help="Aligned original PCM WAV starting at zero")
    parser.add_argument("speech", type=Path, help="Speech mask SRT")
    parser.add_argument("--protected", type=Path, help="Additional protected SRT")
    parser.add_argument("--adjacent", action="store_true", help="Measure possible cue extensions")
    args = parser.parse_args()
    speech = [(a, b) for a, b, _ in read_intervals(args.speech)]
    protected = [(a, b) for a, b, _ in read_intervals(args.protected)] if args.protected else []
    report = {"digital_silence_ms": silence_windows(args.audio, speech + protected)}
    if args.adjacent:
        report["adjacent_capacity"] = adjacent_capacity(args.audio, speech, protected)
    print(json.dumps(report))


if __name__ == "__main__":
    main()
