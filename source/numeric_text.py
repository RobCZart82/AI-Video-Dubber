# SPDX-License-Identifier: GPL-3.0-or-later
"""Shared literal number handling for manual phrases and review."""
import re

# A dash after a digit separates range endpoints, as in 20-40 Hz.
NUMBER = r"(?:(?<!\w)[+−-][ \t]*)?[0-9]+(?:[.,][0-9]+)*"


def normalize_token(token):
    return "".join(token.split()).replace("−", "-")


def numbers(text):
    return (normalize_token(m.group()) for m in re.finditer(NUMBER, text))


# Keep binary operators separate from signed numbers. Leave ordinary
# hyphenated words alone, including Hungarian suffixes after digits.
SYMBOL = r"[%#♯♭±≥≤<>/=+×÷]|(?<=\d)[−–-](?=\s*\d)"


def normalize_symbol(token):
    return normalize_token(token).replace("♯", "#").replace("–", "-")


UNIT = r"(?:%|(?:dB|[kM]?Hz|[kM]?Ω|[pnuµμ]?F)\b)"

# Compare related symbols as units even when their individual counts agree.
_EXPRESSION = re.compile(
    r"(?<!\w)[A-Ga-g][#♯♭]|"
    r"(?<!\d)\d+\s*/\s*\d+(?!\d)|"
    r"(?:(?<!\w)[+−-]\s*)?\d+(?:[.,]\d+)?\s*" + UNIT
)


def expressions(text):
    for match in _EXPRESSION.finditer(text):
        value = normalize_symbol(match.group()).replace("μ", "µ")
        yield value[0].upper() + value[1:] if value.endswith(("#", "♭")) else value
