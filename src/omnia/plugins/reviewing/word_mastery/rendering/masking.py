"""Hiding the answer inside the HTML of a swapped-in field (:class:`AnswerMask`).

Pure: no ``aqt``/``anki`` imports. When the type form asks from another field (an example
sentence instead of the definition), that field usually names the answer itself. Every letter
of each occurrence, in any inflection, becomes ``_``; markup, entities and ``[sound:…]`` tags
are left exactly as they are, so the card still plays and looks the same.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from omnia.plugins.reviewing.word_mastery.quiz import AnswerText, CueMasker

# What is never text: a tag, an entity, an Anki sound tag.
_NOT_TEXT = re.compile(r"(<[^>]*>|&#?\w+;|\[sound:[^\]]*\])", re.IGNORECASE)
_LETTER = re.compile(r"\w", re.UNICODE)


def _underscores(text: str) -> str:
    """Every letter of ``text`` as ``_``; spaces, hyphens and apostrophes kept."""
    return _LETTER.sub("_", text)


@dataclass(frozen=True)
class AnswerMask:
    """Hides an answer in HTML, in the text between its tags only."""

    masker: CueMasker = field(default_factory=lambda: CueMasker(hinter=_underscores))

    def apply(self, html: str, answer: AnswerText) -> str:
        """``html`` with every occurrence of ``answer`` in its text masked."""
        if answer.is_empty or not html:
            return html
        parts = _NOT_TEXT.split(html)
        return "".join(
            part if index % 2 else self.masker.mask(part, answer)
            for index, part in enumerate(parts)
        )

    def finds(self, html: str, answer: AnswerText) -> bool:
        """``html`` names ``answer`` somewhere in its text."""
        return self.apply(html, answer) != html
