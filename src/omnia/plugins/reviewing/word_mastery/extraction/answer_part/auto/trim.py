"""Omnia's own way of picking an item's answer part (:class:`AutoPicker`).

Pure: no ``aqt``/``anki`` imports. The item's text, with markup and list markers removed and a
leading part-of-speech label dropped (``(v)``, ``adj.``, ``noun:``), cut at the first `` (`` or
``:`` (what follows is a detail: ``bounce back (informal): to recover`` → ``bounce back``).
"""

from __future__ import annotations

import re

from omnia.core.language.notes.text import strip_markup
from omnia.plugins.reviewing.word_mastery.extraction.answer_part.picker import (
    AnswerPicker,
)

_POS = (
    r"n|v|vt|vi|adj|adv|prep|conj|pron|det|num|int|interj|phr|phr\.?\s?v|pv|"
    r"noun|verb|adjective|adverb|preposition|conjunction|pronoun|idiom|phrase"
)
_LEADING_LABEL = re.compile(
    rf"^\s*(?:\(\s*(?:{_POS})\.?\s*\)|\[\s*(?:{_POS})\.?\s*\]|(?:{_POS})\.(?=\s)|"
    rf"(?:{_POS})\s*:)\s*",
    re.IGNORECASE,
)
_MARKER = re.compile(r"^\s*(?:[•·▪◦*\-–—]+|\(?\d{1,2}[.)])\s*")
_CUT = re.compile(r"\s\(|:")
_SPACES = re.compile(r"\s+")


class AutoPicker(AnswerPicker):
    """Picks an item's words before its details."""

    def pick(self, item: str) -> str | None:
        """The answer part (see the module docstring); None when nothing is left."""
        text = _SPACES.sub(" ", strip_markup(item or "", keep_line_breaks=False))
        text = _LEADING_LABEL.sub("", _MARKER.sub("", text), count=1)
        cut = _CUT.search(text)
        if cut is not None:
            text = text[: cut.start()]
        text = text.strip(" ,;|·-–—")
        return text or None
