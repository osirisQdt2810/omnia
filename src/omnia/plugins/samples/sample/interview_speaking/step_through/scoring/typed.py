"""A typed part's score: the share of its characters typed right (:class:`TypedRatio`).

Answer Grading's measure of a typed answer (good characters over good, wrong and missed ones),
on one part: compared loosely, case and punctuation aside and spaces collapsed, since a part is
a few sentences typed from memory rather than one word.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

import difflib
import re

_LOOSE = re.compile(r"[^\w\s]+")


def _loose(text: str) -> str:
    return " ".join(_LOOSE.sub(" ", (text or "").casefold()).split())


class TypedRatio:
    """Scores a typed answer to one part."""

    @staticmethod
    def ratio(expected: str, typed: str) -> float:
        """``good / (good + wrong + missed)`` characters, 0..1 (0 when nothing was typed)."""
        want, got = _loose(expected), _loose(typed)
        if not got:
            return 0.0
        matcher = difflib.SequenceMatcher(None, want, got, autojunk=False)
        good = sum(block.size for block in matcher.get_matching_blocks())
        wrong = len(got) - good
        missed = len(want) - good
        total = good + wrong + missed
        return good / total if total else 0.0
