# SPDX-License-Identifier: GPL-3.0-or-later
"""Experimental voice-over bed. Control points every 10 ms, linear PCM interpolation."""
from array import array
import math
import sys
import wave

from .audio_preserve import read_pcm16


def _samples(data):
    pcm = array("h", data)
    if sys.byteorder != "little":
        pcm.byteswap()
    return pcm


def _activity(voice, ticks):
    """Imre renders digital silence between clips. Inspect both channels independently."""
    active = bytearray(ticks)
    with wave.open(str(voice), "rb") as src:
        rate = src.getframerate()
        if src.getsampwidth() != 2 or src.getnchannels() not in (1, 2) or rate < 100:
            raise ValueError("Interview mode requires 16-bit mono/stereo PCM narration")
        for i in range((src.getnframes() * 100 + rate - 1) // rate):
            stop = min(src.getnframes(), (i + 1) * rate // 100)
            pcm = _samples(read_pcm16(src, stop - src.tell()))
            if max(pcm) > 90 or min(pcm) < -90:
                if i >= ticks:
                    raise ValueError("Active narration beyond original audio")
                active[i] = 1
    if not any(active):
        raise ValueError("No active interview narration")
    return active


def _ramp(gain, edge, step, length, floor):
    for k in range(1, length):
        i = edge + step * k
        if not 0 <= i < len(gain):
            break
        t = (1 - math.cos(math.pi * k / length)) / 2
        gain[i] = min(gain[i], floor + (1 - floor) * t)


def _lower(gain, start, end, floor, attack, hold, release):
    # Take the quieter curve when the next phrase interrupts recovery.
    end = min(end + hold, len(gain) - 1)
    for i in range(start, end + 1):
        gain[i] = min(gain[i], floor)
    _ramp(gain, start, -1, attack, floor)
    _ramp(gain, end, 1, release, floor)


def _envelope(active, windows, level):
    gain = array("d", [1.0]) * (len(active) + 1)
    for start, end in windows:
        a, b = start // 10, (end + 9) // 10
        # An untranslated window must not suppress the only available speech.
        if any(active[a:b]):
            _lower(gain, a, b, .37, 35, 0, 58)
    i = 0
    while i < len(active):
        if not active[i]:
            i += 1
            continue
        start = i
        while i < len(active) and active[i]:
            i += 1
        _lower(gain, start, i, level, 30, 23, 175)
    return gain


def interview_bed(original, destination, voice, windows, level):
    """Render without loading full-length PCM into memory or changing its layout."""
    if not .20 <= level <= .30:
        raise ValueError("Interview level must be between 0.20 and 0.30")
    with wave.open(str(original), "rb") as src:
        rate, channels, frames = src.getframerate(), src.getnchannels(), src.getnframes()
        if src.getsampwidth() != 2 or channels not in (1, 2) or rate < 100:
            raise ValueError("Expected 16-bit mono/stereo PCM source")
        last = 0
        for start, end in windows:
            if not last <= start < end or end * rate > frames * 1000 + 500:
                raise ValueError("Invalid interview speech interval")
            last = end
        ticks = (frames * 100 + rate - 1) // rate
        gain = _envelope(_activity(voice, ticks), windows, level)
        with wave.open(str(destination), "wb") as out:
            out.setparams(src.getparams())
            for i in range(ticks):
                count = min(frames, (i + 1) * rate // 100) - src.tell()
                raw = read_pcm16(src, count)
                left, right = gain[i], gain[i + 1]
                if left != 1 or right != 1:
                    pcm = _samples(raw)
                    delta = (right - left) / count
                    for j, value in enumerate(pcm):
                        pcm[j] = round(value * (left + (j // channels) * delta))
                    if sys.byteorder != "little":
                        pcm.byteswap()
                    raw = pcm.tobytes()
                out.writeframesraw(raw)
