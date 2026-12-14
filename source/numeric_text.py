# SPDX-License-Identifier: GPL-3.0-or-later
"""Shared literal number handling for manual phrases and review."""
import re

# A dash after a digit separates range endpoints, as in 20-40 Hz.
NUMBER = r"(?:(?<!\w)[+−-][ \t]*)?[0-9]+(?:[.,][0-9]+)*"


def normalize_token(token):
    return "".join(token.split()).replace("−", "-")


def numbers(text):
    return (normalize_token(m.group()) for m in re.finditer(NUMBER, text))
