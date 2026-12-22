"""Omnia's own way of splitting a field into items (:class:`AutoSplitter`).

Pure: no ``aqt``/``anki`` imports. The first that applies:

1. a list (``<li>`` elements): one item each;
2. ``;`` then ``|`` then ``·``, then line breaks, then commas: the field split at the first of
   them it holds, never inside parentheses (``rally (to recover, informally)`` stays one item).

Each item is cleaned of list markers (``•``, ``-``, ``1.``, ``a)``) and spaces; empty and
repeated items are dropped.

:meth:`AutoSplitter.listed` is the strict reading, for a field that may hold one answer or a
list: only the two marks nobody writes inside one answer, a list and ``||``.
"""

from __future__ import annotations

import re

from omnia.core.language.notes.items.splitting.splitter import (
    ItemSplitter,
)
from omnia.core.language.notes.text import strip_markup

_LIST_ITEM = re.compile(r"<li\b[^>]*>(.*?)(?=<li\b|</li>|</[ou]l>|$)", re.I | re.S)
#: The separators tried in order; the first the field holds splits it.
SEPARATORS = (";", "|", "·", "\n", ",")
_MARKER = re.compile(r"^\s*(?:[•·▪◦*\-–—]+|\(?\d{1,2}[.)]|\(?[a-z][.)](?=\s))\s*", re.I)
_SPACES = re.compile(r"\s+")


class AutoSplitter(ItemSplitter):
    """Splits a field by its list, else by the first separator it holds."""

    def split(self, field: str) -> list[str]:
        """The field's items (see the module docstring)."""
        listed = _LIST_ITEM.findall(field or "")
        if listed:
            parts = [strip_markup(part, keep_line_breaks=False) for part in listed]
        else:
            text = strip_markup(field or "", keep_line_breaks=True)
            parts = self._by_separator(text)
        return _cleaned(parts)

    @staticmethod
    def listed(field: str) -> list[str]:
        """The items ``field`` marks as a list: its ``<li>`` elements, else its ``||`` parts.

        ``[]`` when it marks none. :meth:`split` also splits at ``;``, ``|``, ``·``, line
        breaks and commas, which in a field holding ONE answer are punctuation ("Yes, please",
        "colour; color"): a caller that cannot tell which kind of field it reads takes only
        these two marks.
        """
        listed = _LIST_ITEM.findall(field or "")
        if listed:
            return _cleaned(
                [strip_markup(part, keep_line_breaks=False) for part in listed]
            )
        if "||" not in (field or ""):
            return []
        return _cleaned(strip_markup(field, keep_line_breaks=False).split("||"))

    @staticmethod
    def _by_separator(text: str) -> list[str]:
        for separator in SEPARATORS:
            parts = _outside_parentheses(text, separator)
            if len(parts) > 1:
                return parts
        return [text]


def _outside_parentheses(text: str, separator: str) -> list[str]:
    """``text`` split at ``separator`` wherever it is not inside ``()`` or ``[]``."""
    parts: list[str] = []
    depth = 0
    current: list[str] = []
    for char in text:
        if char in "([":
            depth += 1
        elif char in ")]" and depth:
            depth -= 1
        if char == separator and not depth:
            parts.append("".join(current))
            current = []
            continue
        current.append(char)
    parts.append("".join(current))
    return parts


def _cleaned(parts: list[str]) -> list[str]:
    """Markers and spaces trimmed; empty and repeated items dropped (first kept)."""
    seen: set[str] = set()
    out = []
    for part in parts:
        item = _SPACES.sub(" ", _MARKER.sub("", part)).strip(" ,;|·")
        key = item.casefold()
        if item and key not in seen:
            seen.add(key)
            out.append(item)
    return out
