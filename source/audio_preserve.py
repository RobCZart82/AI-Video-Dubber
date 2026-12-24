# SPDX-License-Identifier: GPL-3.0-or-later
"""Build a PCM background using reviewed speech windows, without AI separation."""
import array
import math
import sys
import wave

BLOCK = 8192


def read_pcm16(stream, count):
    data = stream.readframes(count)
    if len(data) != count * stream.getnchannels() * 2:
        raise ValueError("Truncated PCM data")
    return data


def build_background(original, destination, windows, separated=None, fade_ms=35, *, bed_gain_db=0.0):
    """Keep original samples outside windows; use separated PCM or silence inside.

    Inputs are aligned 16-bit PCM WAVs, with identical parameters and length.
    Windows are ordered, non-overlapping (start_ms, end_ms) pairs.
    """
    if not math.isfinite(bed_gain_db) or not -60 <= bed_gain_db <= 0:
        raise ValueError("Background gain must be between -60 and 0 dB")
    if bed_gain_db != 0 and not separated:
        raise ValueError("Background gain requires a separated background")
    gain = 10 ** (bed_gain_db / 20)
    if fade_ms < 0:
        raise ValueError("Negative fade")
    with wave.open(str(original), "rb") as src:
        rate, channels, frames = src.getframerate(), src.getnchannels(), src.getnframes()
        if src.getsampwidth() != 2 or channels not in (1, 2):
            raise ValueError("Expected mono or stereo 16-bit PCM")
        intervals = []
        last = 0
        for start, end in windows:
            if not 0 <= start < end or end * rate > frames * 1000 + 500:
                raise ValueError("Speech interval outside audio duration")
            a, b = round(start * rate / 1000), round(end * rate / 1000)
            if a < last or b <= a or b > frames:
                raise ValueError("Invalid or overlapping speech interval")
            if intervals and a == last:
                intervals[-1] = (intervals[-1][0], b)
            else:
                intervals.append((a, b))
            last = b
        other = wave.open(str(separated), "rb") if separated else None
        try:
            if other and (other.getparams()[:4] != src.getparams()[:4]):
                raise ValueError("Separated background must match original PCM format and duration")
            with wave.open(str(destination), "wb") as dst:
                dst.setparams(src.getparams())
                pos = 0

                def copy_to(end):
                    nonlocal pos
                    while pos < end:
                        count = min(BLOCK, end - pos)
                        dst.writeframesraw(read_pcm16(src, count))
                        if other:
                            read_pcm16(other, count)
                        pos += count

                for a, b in intervals:
                    copy_to(a)
                    fade = min(round(fade_ms * rate / 1000), (b - a) // 2)
                    while pos < b:
                        count = min(BLOCK, b - pos)
                        raw = array.array("h", read_pcm16(src, count))
                        bg = array.array("h", read_pcm16(other, count)) if other else array.array("h", [0]) * len(raw)
                        if sys.byteorder != "little":
                            raw.byteswap()
                            bg.byteswap()
                        for i in range(count):
                            # Only crossfade where unmasked audio borders the window.
                            distance = min(pos + i - a if a else fade,
                                           b - 1 - pos - i if b < frames else fade)
                            # Complementary smoothstep gains have zero slope at
                            # both ends and sum to one for correlated material.
                            weight = 1.0
                            if distance < fade:
                                t = distance / fade
                                weight = t * t * (3 - 2 * t)
                            for ch in range(channels):
                                j = i * channels + ch
                                raw[j] = round(raw[j] * (1 - weight) + bg[j] * gain * weight)
                        if sys.byteorder != "little":
                            raw.byteswap()
                        dst.writeframesraw(raw.tobytes())
                        pos += count
                copy_to(frames)
        finally:
            if other:
                other.close()
