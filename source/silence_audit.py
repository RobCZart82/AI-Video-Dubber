# SPDX-License-Identifier: GPL-3.0-or-later
"""Measure digital silence outside speech and protected intervals, without retiming."""
import argparse
from array import array
import sys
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


def quiet_candidate(pcm, channels, rate):
    """Experimental screen for low, steady broadband noise. Never authorizes retiming."""
    if pcm == bytes(len(pcm)):
        return True
    if rate != 48000:
        return False
    samples = array("h", pcm)
    if sys.byteorder != "little":
        samples.byteswap()
    if max(samples) > 100 or min(samples) < -100:
        return False
    for channel in range(channels):
        data = samples[channel::channels]
        if not any(data):
            continue
        energies = []
        # Check each 10 ms separately so a brief attack cannot hide in a quiet block.
        for start in range(0, len(data), 480):
            block = data[start:start + 480]
            signs = [x > 0 for x in block if x]
            crossings = sum(a != b for a, b in zip(signs, signs[1:]))
            if not 144 <= crossings <= 336:
                return False
            energies.append(sum(x * x for x in block))
        if max(energies) > 2 * min(energies):
            return False
    return True


def adjacent_capacity(path, speech, protected, *, screen_noise=False):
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
                if screen_noise:
                    if not quiet_candidate(pcm, channels, rate):
                        break
                elif pcm != bytes(len(pcm)):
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


def approved_capacity(audio, speech, labels):
    """Intersect contiguous digital silence with explicitly approved SRT regions."""
    with wave.open(str(audio), "rb") as stream:
        duration = stream.getnframes() * 1000 // stream.getframerate()
    score_candidates(speech, [], labels, duration)
    protected = [(a, b) for a, b, label in labels if label == "protected"]
    safe = [(a, b) for a, b, label in labels if label == "safe"]
    result = {}
    for row in adjacent_capacity(audio, speech, protected):
        start, end = speech[row["cue"] - 1]
        before = next((max(0, start - a - 300) for a, b in safe if a < start <= b), 0)
        after = next((max(0, b - end - 300) for a, b in safe if a <= end < b), 0)
        result[start, end] = min(before, row["before_ms"]), min(after, row["after_ms"])
    return result


def assess_fit(speech, capacities, details):
    """Compare unshortened PCM with measured space, without changing audio."""
    slots = {window: i for i, window in enumerate(speech, 1)}
    available = {row["cue"]: row for row in capacities}
    results = []
    for item in details:
        start, end = item["start_ms"], item["end_ms"]
        cue = slots.get((start, end))
        frames = item.get("full_frames_48k")
        if cue is None or type(frames) is not int or frames <= 0:
            raise ValueError("Expected fresh measured fallback details matching the target SRT")
        room = available.get(cue, {})
        needed = max(0, (frames + 47) // 48 - (end - start))
        after = min(needed, room.get("after_ms", 0))
        before = min(needed - after, room.get("before_ms", 0))
        results.append({"cue": cue, "needed_ms": needed, "after_ms": after,
                        "before_ms": before, "shortfall_ms": needed - after - before})
    return results


def score_candidates(speech, capacities, reference, duration_ms):
    """Compare only proposed extensions against independent, ordered SRT labels."""
    if not reference:
        raise ValueError("Empty listening reference")
    previous = 0
    for start, end, label in reference:
        if label not in ("safe", "protected") or not previous <= start < end <= duration_ms:
            raise ValueError("Expected ordered safe/protected labels within audio")
        previous = end
    totals = {"safe_ms": 0, "protected_ms": 0, "unreviewed_ms": 0, "conflicts": []}
    index = 0
    for row in capacities:
        start, end = speech[row["cue"] - 1]
        for a, b in ((start - row["before_ms"], start), (end, end + row["after_ms"])):
            if a == b:
                continue
            totals["unreviewed_ms"] += b - a
            while index < len(reference) and reference[index][1] <= a:
                index += 1
            j = index
            while j < len(reference) and reference[j][0] < b:
                left, right, label = reference[j]
                lo, hi = max(a, left), min(b, right)
                totals[label + "_ms"] += hi - lo
                totals["unreviewed_ms"] -= hi - lo
                if label == "protected":
                    totals["conflicts"].append({"cue": row["cue"], "start_ms": lo, "end_ms": hi})
                j += 1
    return totals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audio", type=Path, help="Aligned original PCM WAV starting at zero")
    parser.add_argument("speech", type=Path, help="Speech mask SRT")
    parser.add_argument("--protected", type=Path, help="Additional protected SRT")
    parser.add_argument("--adjacent", action="store_true", help="Measure possible cue extensions")
    parser.add_argument("--review", type=Path,
                        help="Measure full narration fit using fresh review JSON and target SRT")
    parser.add_argument("--screen-noise", action="store_true",
                        help="Separately estimate unverified low-noise candidates at 48 kHz")
    parser.add_argument("--reference", type=Path,
                        help="Independent SRT labelled safe or protected, used only for scoring")
    args = parser.parse_args()
    if args.reference and args.protected and args.reference.samefile(args.protected):
        parser.error("Use a reference independent of the protection mask")
    speech = [(a, b) for a, b, _ in read_intervals(args.speech)]
    protected = [(a, b) for a, b, _ in read_intervals(args.protected)] if args.protected else []
    report = {"digital_silence_ms": silence_windows(args.audio, speech + protected)}
    if args.adjacent or args.review or args.reference:
        report["adjacent_capacity"] = adjacent_capacity(args.audio, speech, protected)
    if args.screen_noise:
        with wave.open(str(args.audio), "rb") as audio:
            if audio.getframerate() != 48000:
                parser.error("--screen-noise requires 48 kHz audio")
        report["unverified_capacity"] = adjacent_capacity(
            args.audio, speech, protected, screen_noise=True)
    if args.review:
        review = json.loads(args.review.read_text(encoding="utf-8-sig"))
        details = review.get("narration_fallback_details", review.get("details"))
        if not isinstance(details, list):
            parser.error("Review lacks measured narration details")
        report["narration_fit"] = assess_fit(speech, report["adjacent_capacity"], details)
        if args.screen_noise:
            report["unverified_fit"] = assess_fit(speech, report["unverified_capacity"], details)
    if args.reference:
        reference = read_intervals(args.reference)
        with wave.open(str(args.audio), "rb") as audio:
            duration = audio.getnframes() * 1000 // audio.getframerate()
        for key in ("adjacent_capacity", "unverified_capacity"):
            if key in report:
                report[key + "_score"] = score_candidates(speech, report[key], reference, duration)
    print(json.dumps(report))


if __name__ == "__main__":
    main()
