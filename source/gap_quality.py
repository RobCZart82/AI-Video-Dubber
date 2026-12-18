# SPDX-License-Identifier: GPL-3.0-or-later
"""Compare original and dubbed audio in reviewed speech-free intervals."""
import argparse
from array import array
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import wave

from .dub import audio_track, cues, probe


def gap_windows(intervals, frames, rate, *, guard_ms=250, minimum_ms=1500, maximum_ms=5000):
    """Return bounded frame ranges outside the speech mask and its edge guards."""
    if guard_ms < 0 or minimum_ms <= 2 * guard_ms or maximum_ms < minimum_ms:
        raise ValueError("Require 0 <= 2 * guard < minimum <= maximum")
    duration_ms = frames * 1000 / rate
    previous = 0
    gaps = []
    for start, end in [*intervals, (duration_ms, duration_ms)]:
        if start < previous or end < start or end > duration_ms:
            raise ValueError("Speech intervals must be ordered and within both audio tracks")
        if start - previous >= minimum_ms:
            a = round((previous + guard_ms) * rate / 1000)
            b = round((start - guard_ms) * rate / 1000)
            maximum = max(1, round(maximum_ms * rate / 1000))
            count = max(1, math.ceil((b - a) / maximum))
            gaps.extend((a + (b - a) * i // count, a + (b - a) * (i + 1) // count)
                        for i in range(count))
        previous = end
    return gaps


def metrics(values):
    xx, yy, xy, clipped, samples = values
    return {
        "samples": samples,
        "normalized_correlation": xy / math.sqrt(xx * yy) if xx and yy else None,
        "level_change_db": 10 * math.log10(yy / xx) if xx and yy else None,
        "dub_full_scale_samples": clipped,
    }


def evaluate_pcm(original, dubbed, intervals, *, guard_ms=250, minimum_ms=1500, maximum_ms=5000):
    """Compare aligned PCM without fitting a delay or gain."""
    with wave.open(str(original), "rb") as a, wave.open(str(dubbed), "rb") as b:
        channels, width, rate, frames_a = a.getnchannels(), a.getsampwidth(), a.getframerate(), a.getnframes()
        frames_b = b.getnframes()
        if (channels not in (1, 2) or width != 2 or b.getsampwidth() != 2
                or b.getnchannels() != channels or b.getframerate() != rate or not min(frames_a, frames_b)):
            raise ValueError("Expected matching, nonempty mono/stereo 16-bit PCM formats")
        if abs(frames_a - frames_b) > rate:
            raise ValueError("Audio durations differ by more than one second")
        windows = gap_windows(intervals, min(frames_a, frames_b), rate, guard_ms=guard_ms,
                              minimum_ms=minimum_ms, maximum_ms=maximum_ms)
        reports = []
        total = [[0] * 5 for _ in range(channels)]
        for start, end in windows:
            a.setpos(start)
            b.setpos(start)
            per_channel = [[0] * 5 for _ in range(channels)]
            remaining = end - start
            while remaining:
                n = min(8192, remaining)
                raw = [a.readframes(n), b.readframes(n)]
                if any(len(part) != n * channels * 2 for part in raw):
                    raise ValueError("Truncated PCM data")
                samples = [array("h", part) for part in raw]
                if sys.byteorder != "little":
                    for part in samples:
                        part.byteswap()
                for i, (x, y) in enumerate(zip(*samples)):
                    m = per_channel[i % channels]
                    m[0] += x * x
                    m[1] += y * y
                    m[2] += x * y
                    m[3] += y in (-32768, 32767)
                    m[4] += 1
                remaining -= n
            for channel, values in enumerate(per_channel):
                total[channel] = [x + y for x, y in zip(total[channel], values)]
            combined = [sum(parts) for parts in zip(*per_channel)]
            reports.append({"start_ms": round(start * 1000 / rate), "end_ms": round(end * 1000 / rate),
                            **metrics(combined), "per_channel": [metrics(v) for v in per_channel]})
        combined = [sum(parts) for parts in zip(*total)]
        return {"status": "measured" if reports else "no_eligible_gaps",
                "sample_rate": rate, "channels": channels, "original_frames": frames_a,
                "dubbed_frames": frames_b, "guard_ms": guard_ms, "minimum_gap_ms": minimum_ms,
                "maximum_window_ms": maximum_ms, "windows": reports, "summary": metrics(combined),
                "per_channel": [metrics(v) for v in total]}


def select_audio(tracks, index, language=None):
    if index is not None:
        selected = audio_track(tracks, index)
    elif language:
        matches = [t for t in tracks if t["codec_type"] == "audio"
                   and (t.get("tags") or {}).get("language", "").lower() == language]
        selected = matches[0] if len(matches) == 1 else None
    else:
        selected = audio_track(tracks)
    if selected is None:
        raise ValueError("Select an unambiguous audio stream index")
    if int(selected.get("channels", 0)) not in (1, 2) or not selected.get("sample_rate"):
        raise ValueError("Select mono or stereo audio with a known sample rate")
    if abs(float(selected.get("start_time", 0) or 0)) > 0.001:
        raise ValueError("Audio must start at zero")
    return selected


def evaluate_media(original, dubbed, mask, *, source_stream=None, dub_stream=None,
                   guard_ms=250, minimum_ms=1500, maximum_ms=5000):
    source = select_audio(probe(Path(original)), source_stream)
    target = select_audio(probe(Path(dubbed)), dub_stream, "hun")
    channels, rate = int(source["channels"]), int(source["sample_rate"])
    if int(target["channels"]) != channels:
        raise ValueError("Source and dubbed audio must have the same channel count")
    text = Path(mask).read_text(encoding="utf-8-sig")
    intervals = [(a, b) for a, b, _ in cues(text)] if text.strip() else []
    with tempfile.TemporaryDirectory() as folder:
        paths = [Path(folder) / "original.wav", Path(folder) / "dubbed.wav"]
        for video, track, output in ((original, source, paths[0]), (dubbed, target, paths[1])):
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(Path(video).resolve()),
                            "-map", f"0:{track['index']}", "-c:a", "pcm_s16le", "-ar", str(rate),
                            str(output)], check=True)
        result = evaluate_pcm(*paths, intervals, guard_ms=guard_ms, minimum_ms=minimum_ms,
                              maximum_ms=maximum_ms)
    result["source_stream"] = int(source["index"])
    result["dub_stream"] = int(target["index"])
    result["limitations"] = ("Selected speech-free gaps only, with edge guards. No delay or gain fitting. "
                             "Resampling and AAC can change samples. This does not measure music "
                             "preservation during speech or subjective quality.")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("original", "dubbed", "speech_mask"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--source-stream", type=int, help="Absolute original stream index, default first audio")
    parser.add_argument("--dub-stream", type=int, help="Absolute dubbed stream index, default unique Hungarian audio")
    parser.add_argument("--guard-ms", type=int, default=250)
    parser.add_argument("--minimum-ms", type=int, default=1500, help="Minimum gap before applying guards")
    parser.add_argument("--maximum-ms", type=int, default=5000, help="Maximum reported window length")
    args = parser.parse_args()
    try:
        result = evaluate_media(args.original, args.dubbed, args.speech_mask,
                                source_stream=args.source_stream, dub_stream=args.dub_stream,
                                guard_ms=args.guard_ms, minimum_ms=args.minimum_ms,
                                maximum_ms=args.maximum_ms)
    except (OSError, ValueError, wave.Error, subprocess.SubprocessError) as exc:
        parser.exit(1, f"Gap review failed: {exc}\n")
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
