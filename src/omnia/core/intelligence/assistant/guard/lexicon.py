"""The words that say a question is about Omnia or about Anki (the scope guard's lexicon).

Two lists of TERMS, in the tokenizer's form (folded words, and ``a+b`` pairs):

* **Omnia's**: "omnia" and its own surfaces, every registered feature's name and id, every
  sample's title. A feature named with two words counts only as the pair ("memory+stage"), so
  "memory" alone in a question about something else is not a hit.
* **Anki's**: Anki's own names and nouns (deck, FSRS, cloze, note type…), and the distinctive
  terms of the Anki manual's links (:meth:`~..knowledge.AnkiManualLinks.vocabulary`).

Generic words that happen to be a button's name ("hard", "good") or a feature's ("check") are
not here: they are as likely in a question about anything else. Coverage and the BM25 score
decide for those.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from itertools import pairwise

from omnia.core.intelligence.assistant.knowledge.retrieval.tokenizer import Tokenizer

#: Omnia's own names beyond the registry: the add-on, its windows and its companions.
_OMNIA_PHRASES = (
    "omnia",
    "omnia-infer",
    # Its name before 0.4: a learner may still ask about it by that name.
    "omnia-llm",
    "sync",
    "đồng bộ",
    "ai settings",
    "native runtime",
    # Its name on screen since the clippers got their own page beside it.
    "local model",
    "model trên máy",
    "per feature",
    "clipper",
    "web clipper",
    "desktop clipper",
    "kokoro",
    "piper",
    "trợ lý omnia",
    "cài đặt ai",
)

#: Anki's own names and nouns, EN and VI.
_ANKI_PHRASES = (
    "anki",
    "ankiweb",
    "ankidroid",
    "ankimobile",
    "ankiconnect",
    "flashcard",
    "flashcards",
    "deck",
    "subdeck",
    "fsrs",
    "cloze",
    "apkg",
    "reviewer",
    "note type",
    "card type",
    "card template",
    "answer button",
    "due card",
    "new card",
    "review card",
    "learning card",
    "spaced repetition",
    "bộ thẻ",
    "thẻ ghi nhớ",
    "lượt ôn",
    "ôn tập",
    "thẻ mới",
    "thẻ đến hạn",
)


class ScopeLexicon:
    """Counts a question's Omnia and Anki terms.

    Args:
        tokenizer: Cuts the phrases the way it cuts a question.
        names: Omnia's registered names: feature names and ids, sample titles.
        anki_terms: More of Anki's terms, already in the tokenizer's form (the manual links').
    """

    def __init__(
        self,
        tokenizer: Tokenizer,
        *,
        names: Iterable[str] = (),
        anki_terms: Iterable[str] = (),
    ) -> None:
        self._omnia = self._terms(tokenizer, [*_OMNIA_PHRASES, *names])
        self._anki = self._terms(tokenizer, _ANKI_PHRASES) | frozenset(anki_terms)

    @property
    def omnia_terms(self) -> frozenset[str]:
        """Every term that names Omnia or a part of it."""
        return self._omnia

    def hits(self, terms: Sequence[str]) -> tuple[int, int]:
        """``(omnia_hits, anki_hits)``: how many distinct terms of each list ``terms`` has."""
        present = set(terms)
        return len(present & self._omnia), len(present & self._anki)

    @staticmethod
    def _terms(tokenizer: Tokenizer, phrases: Iterable[str]) -> frozenset[str]:
        found: set[str] = set()
        for phrase in phrases:
            # As written and folded, so a question typed either way meets it.
            for words in (tokenizer.words(phrase), tokenizer.folded_words(phrase)):
                if len(words) == 1:
                    found.add(words[0])
                elif words:
                    found.update(f"{a}{Tokenizer.PAIR}{b}" for a, b in pairwise(words))
        return frozenset(found)
