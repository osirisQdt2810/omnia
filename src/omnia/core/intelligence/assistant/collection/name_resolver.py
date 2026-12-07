"""Which of the learner's decks and note types a question names, however it is typed.

"my longman pictures deck", "Longman Picture", "longman picture::unit 1" and, for a deck named in
Vietnamese, the name typed with or without its accents all name the same deck. Both sides are cut
by the Assistant's tokenizer (folded accents, casefolded, plural "s" dropped, function words
out), and a name is found when its words stand together in the question, in order. A word of five
letters or more may be one letter off ("longmann"), so a typo still finds the deck.

A hierarchical name ``Parent::Child`` is found by its whole path or by its last part. A name of
one word ("Spanish", "Default") is found only when the question also says it is talking about
a deck, a card or a note type: otherwise "How do I say hello in Spanish?" would read as a question
about the learner's Spanish deck.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from difflib import SequenceMatcher
from typing import ClassVar, Optional

from omnia.core.intelligence.assistant.knowledge.retrieval.tokenizer import (
    Tokenizer,
    fold,
)


class NameResolver:
    """Finds the deck and note type names a question uses (see the module docstring).

    Args:
        tokenizer: Cuts names and questions the same way.
    """

    #: Words (folded) that say the question is about the learner's own Anki: a one-word name
    #: counts only beside one of them. "the" and "bo" are Vietnamese "thẻ" (card) and "bộ".
    COMPANIONS: ClassVar[frozenset[str]] = frozenset(
        {
            "deck",
            "subdeck",
            "card",
            "note",
            "notetype",
            "template",
            "field",
            "preset",
            "the",
            "bo",
            "loai",
            "mau",
        }
    )
    #: How alike two long words must be to count as the same (one letter off in a word of 6).
    FUZZY_RATIO: ClassVar[float] = 0.83
    FUZZY_MIN_LENGTH: ClassVar[int] = 5

    def __init__(self, tokenizer: Tokenizer) -> None:
        self._tokenizer = tokenizer

    @property
    def tokenizer(self) -> Tokenizer:
        """How it cuts a question (the collection index reads a question's words with it)."""
        return self._tokenizer

    def find(self, question: str, names: Iterable[str], *, limit: int = 3) -> list[str]:
        """The names ``question`` uses, the most specific first, at most ``limit``."""
        words = self._tokenizer.folded_words(question)
        companion = bool(self.COMPANIONS.intersection(words))
        scored = []
        for name in dict.fromkeys(names):
            score = self._score(words, name, companion)
            if score:
                scored.append((-score, len(name), name))
        return [name for *_rank, name in sorted(scored)[:limit]]

    def best(self, written: str, names: Iterable[str]) -> Optional[str]:
        """The one name ``written`` stands for: a name as a tool's argument carries it.

        The name itself (case and accents aside), else a deck's last part ("Unit 1" for
        ``English::Unit 1``), else the closest name as :meth:`find` reads it (a one-word name
        included: the argument IS a name). None when nothing is close.
        """
        options = list(dict.fromkeys(names))
        wanted = fold(written).casefold().strip()
        if not wanted:
            return None
        for leaf in (False, True):
            for name in options:
                part = name.rpartition("::")[2] if leaf else name
                if fold(part).casefold().strip() == wanted:
                    return name
        found = self.find(f"{written} deck", options, limit=1)
        return found[0] if found else None

    def mentions(self, question: str, names: Iterable[str]) -> int:
        """How many of ``names`` the question uses (the scope guard counts them as Anki's)."""
        return len(self.find(question, names, limit=1_000_000))

    # --- matching -------------------------------------------------------------------------
    def _score(self, words: Sequence[str], name: str, companion: bool) -> float:
        best = 0.0
        full = self._tokenizer.folded_words(name.replace("::", " "))
        leaf = self._tokenizer.folded_words(name.rpartition("::")[2])
        for candidate, weight in ((full, 1.0), (leaf, 0.9)):
            if not candidate or (len(candidate) == 1 and not companion):
                continue
            if self._contains(words, candidate):
                best = max(best, len(candidate) * weight)
        return best

    def _contains(self, words: Sequence[str], phrase: Sequence[str]) -> bool:
        """Whether ``phrase``'s words stand together, in order, in ``words``."""
        size = len(phrase)
        return any(
            all(self._same(words[start + i], phrase[i]) for i in range(size))
            for start in range(len(words) - size + 1)
        )

    def _same(self, word: str, other: str) -> bool:
        if word == other:
            return True
        if min(len(word), len(other)) < self.FUZZY_MIN_LENGTH:
            return False
        return SequenceMatcher(None, word, other).ratio() >= self.FUZZY_RATIO
