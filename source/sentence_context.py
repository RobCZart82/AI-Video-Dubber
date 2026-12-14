# SPDX-License-Identifier: GPL-3.0-or-later
"""Conservative English ASR boundary repair and read-only cue context."""
import re

_LABEL = re.compile(r"^(?:[-–—♪♫\[(]|[^:!?.,]{1,40}:\s)")
_DANGLING = re.compile(r"\b(?:the|an|my|your|our|their|because of|in order to)\.$", re.I)


def marked(text):
    return bool(_LABEL.match(text.lstrip()))


def join_text(left, right):
    """Caller checks touching timestamps and group size before joining."""
    if marked(left) or marked(right):
        return None
    if _DANGLING.search(left) and re.match(r"[a-z]", right):
        return left[:-1] + " " + right
    if left.rstrip("\"'”’»)]").endswith((".", "!", "?", "…")):
        return None
    return left + " " + right


def neighbours(items, index):
    """Return bounded original English context, never model-generated history."""
    start, end, current = items[index]
    if marked(current):
        return {}
    result = {}
    for label, pos in (("Previous", index - 1), ("Next", index + 1)):
        if 0 <= pos < len(items):
            a, b, text = items[pos]
            if max(start-b, a-end) <= 3000 and not marked(text):
                result[label] = text[-200:] if pos < index else text[:200]
    return result
