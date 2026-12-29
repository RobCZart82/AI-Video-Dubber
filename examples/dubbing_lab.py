# SPDX-License-Identifier: GPL-3.0-or-later
"""Offline review experiments. All speech buffers are mono PCM16LE at 48 kHz."""
from array import array
from fractions import Fraction
import math
from pathlib import Path
import re
import subprocess
import sys
import wave

from source.speech_mask import stamp

RATE = 48000


def scripts(rows, glossary):
    """Return display and speech SRT from reviewed (start_ms, end_ms, text) rows."""
    pattern = re.compile(r"(?<![\w/@.-])(?:" +
                         "|".join(map(re.escape, sorted(glossary, key=len, reverse=True))) +
                         r")(?![\w/@-]|\.\w)") if glossary else None
    display, speech = [], []
    last = 0
    for i, (start, end, text) in enumerate(rows, 1):
        visible, sep, spoken = text.replace("\xad", "").partition("|")
        if not sep:
            spoken = pattern.sub(lambda m: glossary[m[0]], visible) if pattern else visible
        if start < last or end <= start or not visible.strip() or not spoken.strip():
            raise ValueError("Invalid review row")
        header = f"{i}\n{stamp(start)} --> {stamp(end)}\n"
        display.append(header + visible)
        speech.append(header + spoken)
        last = end
    return tuple("\n\n".join(items) + "\n" for items in (display, speech))


def millimetres(whole, numerator, denominator):
    if whole < 0 or not 0 <= numerator < denominator:
        raise ValueError("Expected a positive denominator and a proper fraction")
    value = (whole + Fraction(numerator, denominator)) * Fraction(254, 10)
    return f"{float(value):.1f}".replace(".", ",") + " mm"


def samples(data):
    pcm = array("h", data)
    if sys.byteorder != "little":
        pcm.byteswap()
    return pcm


def encode(pcm):
    if sys.byteorder != "little":
        pcm.byteswap()
    return pcm.tobytes()


def prepare_clip(data):
    """Keep 30/70 ms around speech, scale RMS with peak headroom and fade edges."""
    pcm = samples(data)
    first = next((i for i, v in enumerate(pcm) if abs(v) > 90), None)
    if first is None:
        raise ValueError("Silent clip")
    tail = next(i for i, v in enumerate(reversed(pcm)) if abs(v) > 90)
    pcm = pcm[max(0, first - 1440):len(pcm) - tail + 3360]
    rms = math.sqrt(sum(x * x for x in pcm) / len(pcm))
    gain = min(3450 / rms, 23900 / max(map(abs, pcm)))
    fade = min(480, len(pcm) // 2)
    for i, x in enumerate(pcm):
        pcm[i] = round(x * gain * min(1, (i + 1) / fade, (len(pcm) - i) / fade)) if fade else round(x * gain)
    return encode(pcm)


def place_words(track, edits):
    """Insert reviewed clips at exact beats or speaker turns, never overwrite speech."""
    if len(track) % 2:
        raise ValueError("Incomplete PCM frame")
    out = bytearray(track)
    last = 0
    for start, end, clip in edits:
        a, b = start * 96, end * 96
        if (a < last or b > len(out) or not any(clip) or len(clip) % 2
                or len(clip) > b - a or any(out[a:b])):
            raise ValueError("Invalid, occupied or too short narration window")
        out[a:a + len(clip)] = clip
        last = b
    return bytes(out)


def mask_windows(rows):
    merged = []
    for a, b in sorted(rows):
        if not 0 <= a < b:
            raise ValueError("Invalid source interval")
        a, b = max(0, a - 70), b + 80
        if merged and a <= merged[-1][1] + 120:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    return merged


def gain_db(ms, music, tails):
    """Linear ramps in dB. Original speech tails override instrument windows."""
    def weight(a, b, ramp):
        return max(0, min(1, 1 + min(ms - a, b - ms) / ramp))

    lift = max((weight(a, b, 110) for a, b in music), default=0)
    duck = max((weight(a, b, 100) for a, b in tails), default=0)
    return min(-24 + 16 * lift, -8 - 19 * duck)


def render_bed(source, destination, music, tails):
    """Apply the envelope only to the separated bed, before preserved_bed."""
    music, tails = list(music), list(tails)
    if any(not 0 <= a < b for a, b in music + tails):
        raise ValueError("Invalid mix interval")
    with wave.open(str(source)) as src:
        rate, channels = src.getframerate(), src.getnchannels()
        if src.getsampwidth() != 2:
            raise ValueError("PCM16 required")
        with Path(destination).open("xb") as file, wave.open(file, "wb") as out:
            out.setparams(src.getparams())
            while src.tell() < src.getnframes():
                start = src.tell()
                block = samples(src.readframes(rate))
                if not block:
                    raise ValueError("Truncated WAV")
                last_ms = -1
                for i, x in enumerate(block):
                    ms = (start + i // channels) * 1000 // rate
                    if ms != last_ms:
                        gain = 10 ** (gain_db(ms, music, tails) / 20)
                        last_ms = ms
                    block[i] = round(x * gain)
                out.writeframesraw(encode(block))


def package(mixed, subtitles, destination):
    """AVD export with original audio first, Hungarian second -> HU-first review copy."""
    def digest(path, stream):
        return subprocess.check_output(["ffmpeg", "-v", "error", "-i", path, "-map", "0:v:0",
                                        "-map", stream, "-c", "copy", "-f", "streamhash", "-"])

    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-n", "-i", mixed, "-i", subtitles,
                    "-map", "0:v:0", "-map", "0:a:1", "-map", "0:a:0", "-map", "1:s:0",
                    "-c", "copy", "-c:s", "mov_text", "-metadata:s:s:0", "language=hun",
                    "-disposition:a:0", "default", "-disposition:a:1", "0",
                    "-movflags", "+faststart", destination], check=True)
    if digest(mixed, "0:a:0") != digest(destination, "0:a:1"):
        raise ValueError("Original streams changed")
    subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-i", destination, "-map", "0:v",
                    "-map", "0:a", "-f", "null", "-"], check=True)


def question_voice(data):
    """Listening comparison only. Coupled pitch and speed change, not a second voice."""
    pcm = samples(data)
    if not pcm:
        raise ValueError("Empty PCM")
    changed = array("h")
    for pos in range(0, len(pcm) * 1000, 1065):
        i, fraction = divmod(pos, 1000)
        right = pcm[min(i + 1, len(pcm) - 1)]
        changed.append(round(pcm[i] + (right - pcm[i]) * fraction / 1000))
    return encode(changed)


def compare_lengths(windows, baseline, revised):
    """Report only aggregate fit counts for two sets of raw 48 kHz mono clips."""
    if not windows or len(windows) != len(baseline) or len(windows) != len(revised):
        raise ValueError("Both runs need the same nonempty windows")

    def count(clips):
        fit = faster = review = 0
        for duration_ms, data in zip(windows, clips):
            if duration_ms <= 0 or not data or len(data) % 2:
                raise ValueError("Invalid trial")
            capacity = duration_ms * 96
            if len(data) <= capacity:
                fit += 1
            elif len(data) * 4 <= capacity * 5:
                faster += 1
            else:
                review += 1
        return dict(normal=fit, accelerated=faster, over_limit=review)

    return count(baseline), count(revised)
