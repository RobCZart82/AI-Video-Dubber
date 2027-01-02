# SPDX-License-Identifier: GPL-3.0-or-later
"""Experimental voice-over bed. Control points every 10 ms, linear PCM interpolation."""
from array import array
import math
import sys
import wave

from .audio_preserve import read_pcm16
from .demo_onsets import recover_demos


def _samples(data):
    pcm = array("h", data)
    if sys.byteorder != "little":
        pcm.byteswap()
    return pcm


def _activity(voice, ticks, power=None):
    """Imre renders digital silence between clips. Inspect both channels independently."""
    active = bytearray(ticks)
    with wave.open(str(voice), "rb") as src:
        rate = src.getframerate()
        if src.getsampwidth() != 2 or src.getnchannels() not in (1, 2) or rate < 100:
            raise ValueError("Interview mode requires 16-bit mono/stereo PCM narration")
        channels = src.getnchannels()
        pending = False
        for i in range((src.getnframes() * 100 + rate - 1) // rate):
            stop = min(src.getnframes(), (i + 1) * rate // 100)
            pcm = _samples(read_pcm16(src, stop - src.tell()))
            # Compare mean squares per channel so opposite phases cannot cancel.
            continuing = 0 < i <= ticks and active[i - 1]
            threshold = 45 if continuing else 90
            count = len(pcm) // channels
            energy = max(sum(x * x for x in pcm[ch::channels]) / count
                         for ch in range(channels))
            if power is not None and i < ticks:
                power[i] = energy
            loud = energy > threshold**2
            if loud and i >= ticks:
                raise ValueError("Active narration beyond original audio")
            if loud and continuing:
                active[i] = 1
            elif loud and pending:
                active[i - 1] = active[i] = 1
            pending = loud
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


def _restore_speech(gain, active, start, end):
    """Return to the original over 100 ms, without raising an adjacent voice."""
    i = start
    while i < end:
        if active[i]:
            i += 1
            continue
        first = i
        # A previous release must not reappear after the untranslated cue.
        # Look at most 3.08 s past it (maximum mask tail plus its fade).
        stop = min(len(active), end + 250 + 58)
        while i < stop and not active[i]:
            i += 1
        # Leave the next 300 ms attack intact if there is room after the cue.
        fade_end = i - 30 if i < len(active) and i - end >= 30 else i
        for j in range(first + 1, fade_end + 1):
            distance = min(j - first, 10)
            if i < len(active):
                distance = min(distance, fade_end - j)
            weight = (1 - math.cos(math.pi * distance / 10)) / 2
            gain[j] += (1 - gain[j]) * weight


def _envelope(active, windows, level):
    gain = array("d", [1.0]) * (len(active) + 1)
    untranslated = []
    for start, end in windows:
        # Never let a shared fractional tick trigger a whole source cue.
        a, b = (start + 9) // 10, end // 10
        first = active.find(b"\x01\x01", a, b)
        if first < 0:
            if untranslated and untranslated[-1][1] == a:
                untranslated[-1] = (untranslated[-1][0], b)
            elif b > a:
                untranslated.append((a, b))
            continue
        last = active.rfind(b"\x01\x01", a, b) + 2
        # Limit the influence of a broad subtitle around a short spoken line.
        _lower(gain, max(a, first - 50), min(b, last + 250), .37, 35, 0, 58)
    i = 0
    while i < len(active):
        if not active[i]:
            i += 1
            continue
        start = i
        while i < len(active) and active[i]:
            i += 1
        _lower(gain, start, i, level, 30, 23, 175)
    for a, b in untranslated:
        _restore_speech(gain, active, a, b)
    return gain


def _rolling_power(values):
    """Mean squared amplitude over 450 ms, edge windows use available ticks."""
    sums = array("d", [0.0])
    for value in values:
        sums.append(sums[-1] + value)
    for i in range(len(values)):
        a, b = max(0, i - 22), min(len(values), i + 23)
        yield (sums[b] - sums[a]) / (b - a)


def _limit_speech_pauses(gain, active, windows):
    """Cap only gaps bracketed by narration within continuous translated speech."""
    previous = None
    last_end = None
    for start, end in windows:
        first, stop = (start + 9) // 10, end // 10
        if start != last_end or not any(active[first:stop]):
            previous = None
        last_end = end
        for i in range(first, stop):
            if not active[i]:
                continue
            # 10 ms ticks. Both endpoints already have the stricter voice cap.
            if previous is not None and 0 < i - previous - 1 <= 200:
                for j in range(previous + 1, i):
                    gain[j] = min(gain[j], .28)
            previous = i


def _duck_speech_starts(gain, active, windows):
    """Cover up to 200 ms of source speech before its first voiced tick."""
    for start, end in windows:
        a, b = start // 10, end // 10
        first = active.find(b"\x01", (start + 9) // 10, min(b, a + 21))
        if first > a:
            # Follow the existing stereo gain. Leave the normal release alone.
            _lower(gain, a, first, gain[first], 8, 0, 1)


def _sidechain(src, voice, ticks, windows):
    key = array("d", [0.0]) * ticks
    active = _activity(voice, ticks, key)
    original = array("d")
    channels, rate = src.getnchannels(), src.getframerate()
    for i in range(ticks):
        count = min(src.getnframes(), (i + 1) * rate // 100) - src.tell()
        raw = read_pcm16(src, count)
        # Compare the same voiced instants. Otherwise silence at the edge of a
        # sentence biases an equal-level pair toward unnecessary attenuation.
        if active[i]:
            pcm = _samples(raw)
            original.append(sum(x * x for x in pcm) / (count * channels))
        else:
            original.append(0.0)
            key[i] = 0.0
    src.rewind()

    # Equal RMS -> 12.5%. Keep the original bed between 10% and 15%.
    target = array("d", [1.0]) * ticks
    for i, (v, o) in enumerate(zip(_rolling_power(key), _rolling_power(original))):
        if active[i]:
            difference = 10 * math.log10((v + 1) / (o + 1))
            target[i] = max(.10, min(.15, .125 + difference / 120))

    # Look ahead 80 ms, hold 180 ms. Smooth the shared stereo control signal.
    attack, release = math.exp(-10 / 28), math.exp(-10 / 320)
    gain = array("d")
    previous = 1.0
    for i in range(ticks + 1):
        wanted = min(target[max(0, i - 18):i + 9])
        if wanted == 1 and previous > .995:
            previous = 1.0
        else:
            previous = wanted + (previous - wanted) * (attack if wanted < previous else release)
        if (i < ticks and active[i]) or (i and active[i - 1]):
            previous = min(.15, previous)
        gain.append(previous)
    for start, end in windows:
        a, b = (start + 9) // 10, end // 10
        if a < b and not any(active[a:b]):
            _restore_speech(gain, active, a, b)
    _limit_speech_pauses(gain, active, windows)
    return gain, active


def interview_bed(original, destination, voice, windows, level, *, protected=()):
    """Render without loading full-length PCM into memory or changing its layout."""
    if level is not None and not .20 <= level <= .30:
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
        if level is None:
            gain, active = _sidechain(src, voice, ticks, windows)
            recover_demos(src, gain, active, windows)
            _duck_speech_starts(gain, active, windows)
        else:
            active = _activity(voice, ticks)
            gain = _envelope(active, windows, level)
        for start, end, _ in protected:
            if not 0 <= start < end or end * rate > frames * 1000:
                raise ValueError("Protected demonstration outside original audio duration")
            a, b = start // 10, (end + 9) // 10
            # Smooth each edge in the available silence outside the protected clip.
            for edge, step in ((a, -1), (b, 1)):
                width = 0
                for k in range(1, 9):
                    j = edge + step * k
                    if not 0 < j < ticks or active[j - 1] or active[j]:
                        break
                    width = k
                for k in range(1, width):
                    j = edge + step * k
                    gain[j] += (1 - gain[j]) * (1 + math.cos(math.pi * k / width)) / 2
            for j in range(a, b + 1):
                gain[j] = 1.0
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
