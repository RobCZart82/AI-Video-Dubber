# SPDX-License-Identifier: GPL-3.0-or-later
"""Conservative tonal cues in speech-free gaps, measured on the original PCM."""
from array import array
import math
import sys

from .audio_preserve import read_pcm16


def _periods(pcm, rate, channels):
    """Return plausible periods of a 100 ms block, including harmonic multiples."""
    # Average adjacent samples before decimation. Choose the strongest AC channel
    # rather than folding down a possibly out-of-phase stereo recording.
    stride = max(1, round(rate / 4000))
    width = stride * channels
    energy = 0
    for ch in range(channels):
        x = [sum(pcm[j+ch:j+width:channels]) / stride
             for j in range(0, len(pcm)-width+1, width)]
        mean = sum(x) / len(x)
        centered = [v - mean for v in x]
        power = sum(v*v for v in centered)
        if power > energy:
            signal, energy = centered, power
    if energy < len(x) * 16**2:
        return set()

    periods = set()
    # Search for repeating structure from low mains hum to picked notes.
    for lag in range(max(2, round(rate / stride / 900)), round(rate / stride / 45) + 1):
        left, right = signal[:-lag], signal[lag:]
        cross = sum(a*b for a, b in zip(left, right))
        if cross <= 0:
            continue
        norm = sum(a*a for a in left) * sum(b*b for b in right)
        if cross > .70 * math.sqrt(norm):
            periods.add(lag)
    return periods


def _tonal_start(src, first, last, *, check_tail=False):
    """Return the fade start for a sustained tone, or None."""
    rate, channels = src.getframerate(), src.getnchannels()
    previous = set()
    tail = set()
    begin = first - 10 if check_tail else first
    src.setpos(begin * rate // 100)
    for tick in range(begin, min(last, first + 40) - 9, 10):
        count = min(src.getnframes(), (tick + 10) * rate // 100) - src.tell()
        pcm = array("h", read_pcm16(src, count))
        if sys.byteorder != "little":
            pcm.byteswap()
        current = _periods(pcm, rate, channels)
        if tick < first:
            tail = current
            continue
        if current & previous:
            if tick == first + 10 and current & previous & tail:
                return first - 10
            return first
        previous = current
    return None


def recover_demos(src, gain, active, windows):
    """Recover tonal gaps and confirmed mask overruns. Always rewind for rendering."""
    if src.getframerate() < 8000 or not windows:
        return
    blocked = bytearray(active)
    tails = set()
    for start, end in windows:
        a, b = start // 10, (end + 9) // 10
        # Only the trailing 100 ms of a narrated cue can be reclaimed.
        if b - a > 10 and not any(active[b-10:b]) and any(active[a:b-10]):
            tails.add(b)
        blocked[a:b] = b"\1" * (b-a)
    try:
        pos = 0
        while pos < len(active):
            first = blocked.find(b"\0", pos)
            if first < 0:
                break
            last = blocked.find(b"\1", first)
            if last < 0:
                last = len(active)
            pos = last
            if last - first < 30 or gain[first] >= 1:
                continue
            fade_start = _tonal_start(src, first, last, check_tail=first in tails)
            if fade_start is None:
                continue
            # 60 ms raised cosine; leave the last 80 ms for the next lookahead.
            for j in range(fade_start + 1, last + 1):
                fade = min(1, (j - fade_start) / 6)
                if last < len(active):
                    fade = min(fade, (last - j) / 8)
                weight = (1 - math.cos(math.pi * fade)) / 2
                gain[j] += (1 - gain[j]) * weight
    finally:
        src.rewind()
