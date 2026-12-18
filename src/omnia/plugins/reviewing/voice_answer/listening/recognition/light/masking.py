"""The answer, its key phrases and their word forms masked as "…" (:class:`AnswerMask`, pure).

A Light prompt must recall the answer without naming it: "The cat pounced on the mouse." with
"pounce" masked is "The cat … on the mouse.". A word is masked when it shares a base form with a
word of a masked term (the shared de-inflector: "pounced" and "pounce" meet at "pounce"); a term
of several words is masked where all of its words follow one another. A run of masked words is
one "…".

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

import re
from collections.abc import Iterable

from omnia.core.language.notes import word_variants

#: What stands where the answer was.
MASK = "…"
_WORD = re.compile(r"\w+(?:['’]\w+)*")


class AnswerMask:
    """Masks every form of ``terms`` (the answers and key phrases) in a text.

    Args:
        terms: The words and phrases to hide.
    """

    def __init__(self, terms: Iterable[str]) -> None:
        self._terms = sorted(
            (
                words
                for words in (tuple(_forms(w) for w in _WORD.findall(t)) for t in terms)
                if words
            ),
            key=len,
            reverse=True,
        )

    def mask(self, text: str) -> str:
        """``text`` with every term's occurrence replaced by "…" (one per run of words)."""
        tokens = list(_WORD.finditer(text))
        forms = [_forms(token.group()) for token in tokens]
        hidden = [False] * len(tokens)
        for term in self._terms:
            for start in range(len(tokens) - len(term) + 1):
                if all(term[i] & forms[start + i] for i in range(len(term))):
                    hidden[start : start + len(term)] = [True] * len(term)
        out: list[str] = []
        at = 0
        index = 0
        while index < len(tokens):
            if not hidden[index]:
                index += 1
                continue
            end = index
            while end + 1 < len(tokens) and hidden[end + 1]:
                end += 1
            out.append(text[at : tokens[index].start()])
            out.append(MASK)
            at = tokens[end].end()
            index = end + 1
        out.append(text[at:])
        return "".join(out)

    def hides_all(self, text: str) -> bool:
        """Whether nothing but "…" and punctuation is left of ``text`` once masked."""
        return not _WORD.search(self.mask(text))


def _forms(word: str) -> frozenset[str]:
    """``word`` and its likely base forms, lowercase."""
    lower = word.lower().replace("’", "'")
    return frozenset({lower, *(form.lower() for form in word_variants(lower))})
