"""The learner's words for what the code calls by other names, added to a code search.

A learner asks "in what order are they applied?"; the code that answers says ``priority`` and
``ease`` (Anki's word for the grade). BM25 matches words, so a question in the learner's words
finds the guides and misses the code. A short glossary bridges the two: the code's words are
added to the question when the code is searched, never when the guides are (ADR-069).

Matched on folded words and word pairs, in English and Vietnamese. Kept to Omnia's own seams'
vocabulary: a word belongs here only when a learner's question and the code that answers it
name one thing two ways.

**A question's accented words are left out of a code search.** Code is English; the only
Vietnamese in it is the interface's own strings (``Text("…", "…")``), so a Vietnamese question's
words found the modules with the most Vietnamese labels, not the code that answers it. The
feature names it holds are written in English, and they stay.

Pure: stdlib only.
"""

from __future__ import annotations

from collections.abc import Mapping
from itertools import pairwise
from types import MappingProxyType
from typing import ClassVar

from omnia.core.intelligence.assistant.knowledge.retrieval.tokenizer import (
    Tokenizer,
    fold,
)

_GLOSSARY: Mapping[str, str] = MappingProxyType(
    {
        # The ease pipeline: graders run in priority order, and Anki calls a grade an ease.
        "order": "priority",
        "thu+tu": "priority order",
        "grade": "ease grader transformer",
        "grading": "ease grader transformer",
        "graded": "ease grader transformer",
        "grader": "ease transformer priority",
        "diem": "ease grade",
        "cham": "grade ease grader",
        "button": "ease",
        "nut": "ease button",
        # Lateness, as Overdue Guard's code names it.
        "late": "overdue",
        "tre": "overdue late",
        # What the reviewer shows, as the web injector names it.
        "flip": "show answer",
        "lat": "flip show answer",
    }
)


class CodeGlossary:
    """Adds the code's words for the learner's (see the module docstring).

    Args:
        tokenizer: Cuts the question the way the index cut the code.
    """

    TERMS: ClassVar[Mapping[str, str]] = _GLOSSARY

    def __init__(self, tokenizer: Tokenizer) -> None:
        self._tokenizer = tokenizer

    def expand(self, query: str) -> str:
        """``query`` as the code is searched for: its unaccented words, then the code's words
        for the learner's."""
        words = self._tokenizer.folded_words(query)
        present = [*words, *(f"{a}{Tokenizer.PAIR}{b}" for a, b in pairwise(words))]
        added = list(
            dict.fromkeys(self.TERMS[term] for term in present if term in self.TERMS)
        )
        kept = " ".join(word for word in query.split() if fold(word) == word)
        return f"{kept}\n{' '.join(added)}" if added else kept
