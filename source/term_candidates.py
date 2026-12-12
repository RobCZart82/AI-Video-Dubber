# SPDX-License-Identifier: GPL-3.0-or-later
"""Advisory pronunciation candidates for English to Hungarian subtitles."""
import re

from .pronunciation import hungarian_pronunciation

_TOKEN = re.compile(r"[^\W_]+(?:-[^\W_]+)*")
_SKIP = {"and", "the", "for", "that", "this", "you", "are", "with", "from",
         "van", "most", "volt", "mind", "hat", "nap", "nem", "meg", "egy",
         "ide", "igen", "midi", "bpm", "khz", "mhz", "hz", "db", "mm", "cm"}
_ENDINGS = ("ban", "ben", "nak", "nek", "hoz", "hez", "höz", "val", "vel",
            "ból", "ből", "ról", "ről", "ra", "re", "ot", "et", "t", "on", "en")


def _source_key(word, source):
    key = word.casefold()
    if key in source:
        return key
    for ending in _ENDINGS:
        if key.endswith(ending):
            stem = key[:-len(ending)].removesuffix("-")
            if stem in source:
                return stem
    return None


def candidates(groups):
    """Count distinct matched time windows and keep one example per term."""
    found = {}
    for start, end, english, hungarian in groups:
        source = {}
        for word in _TOKEN.findall(english):
            key = word.casefold()
            if (word.isascii() and len(word) >= 3 and key not in _SKIP
                    and any(c.isalpha() for c in word)):
                source.setdefault(key, word)
        seen = set()
        # Terms already handled by the voice dictionary disappear here.
        spoken = set(_TOKEN.findall(hungarian_pronunciation(hungarian)))
        for word in _TOKEN.findall(hungarian):
            if word not in spoken:
                continue
            key = _source_key(word, source)
            if not key or key in seen:
                continue
            seen.add(key)
            term = source[key]
            item = found.setdefault(key, {
                "term": term, "example": word, "interval_ms": [start, end],
                "windows": 0, "marked": False,
            })
            item["windows"] += 1
            if (term[0].isupper() or word[0].isupper() or "-" in term
                    or any(c.isdigit() or c.isupper() for c in term[1:])):
                item["marked"] = True
    result = []
    for item in found.values():
        if item.pop("marked") or item["windows"] >= 2:
            result.append(item)
    return sorted(result, key=lambda x: -x["windows"])
