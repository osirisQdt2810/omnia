"""The Assistant's index of every passage, rebuilt only when a guide changed.

Each time the pane opens, the sources' fingerprints are compared (a guide's path, size and
modification time; the sample guides' text); only a change rebuilds the index, off the main
thread. About 600 KB of guides index in well under a second.

Thread-safe: built and searched from worker threads, the built state swapped in one assignment.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

import threading
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Optional, Protocol

from omnia.core.assistant.knowledge.passage import Passage, SourceRef
from omnia.core.assistant.retrieval.lexical import LexicalRetriever
from omnia.core.assistant.retrieval.picker import PassagePicker, Pool
from omnia.core.assistant.retrieval.retriever import Hit
from omnia.core.assistant.retrieval.tokenizer import Tokenizer
from omnia.core.logging import get_logger

logger = get_logger("assistant")


class KnowledgeSource(Protocol):
    """Where passages come from (:class:`~.knowledge.GuideSource`, the sample guides)."""

    def passages(self) -> list[Passage]:
        """Every passage it has now."""
        ...

    def fingerprint(self) -> str:
        """What changes when its passages do (cheap to compute)."""
        ...


@dataclass(frozen=True)
class QueryStats:
    """How much of a question the guides know about (for the scope guard).

    Attributes:
        words: The question's content words (folded, no pairs).
        coverage: The idf-weighted share of those words that the guides hold, 0..1; a word
            the guides never use weighs the most a word can (so a question about something
            else entirely is near 0, whatever its common words).
        top: The best BM25 score any passage got (0 when none matched).
    """

    words: tuple[str, ...]
    coverage: float
    top: float


@dataclass(frozen=True)
class _Built:
    fingerprint: str
    retriever: LexicalRetriever
    passages: dict[str, Passage]
    sections: dict[tuple[str, str, int], list[Passage]]
    guides: int


class KnowledgeBase:
    """Every source's passages, indexed for search.

    Args:
        sources: The guides, the sample guides.
        tokenizer: How a passage and a question become terms.
    """

    def __init__(
        self, sources: Sequence[KnowledgeSource], tokenizer: Tokenizer
    ) -> None:
        self._sources = list(sources)
        self._tokenizer = tokenizer
        self._built: Optional[_Built] = None
        self._lock = threading.Lock()

    @property
    def tokenizer(self) -> Tokenizer:
        """How text becomes terms here (the guard and the audit use the same)."""
        return self._tokenizer

    def ensure_built(self) -> bool:
        """Build the index, or rebuild it if a source changed. Off the main thread.

        A source that cannot be read (a guide the system refuses, a capability that fails)
        contributes nothing and is logged; the others are still indexed. Never raises.

        Returns:
            True when it was (re)built, False when the index was already current.
        """
        with self._lock:
            fingerprint = "|".join(
                self._fingerprint(source) for source in self._sources
            )
            if self._built is not None and self._built.fingerprint == fingerprint:
                return False
            passages = [p for source in self._sources for p in self._passages(source)]
            self._built = _built(fingerprint, passages, self._tokenizer)
            logger.info(
                "assistant: indexed %d passages from %d pages",
                len(passages),
                self._built.guides,
            )
            return True

    @staticmethod
    def _fingerprint(source: KnowledgeSource) -> str:
        try:
            return source.fingerprint()
        # Boundary: an unreadable source has no fingerprint; it is read again next time.
        except Exception:
            logger.exception("assistant: a guide source cannot be read")
            return "unreadable"

    @staticmethod
    def _passages(source: KnowledgeSource) -> list[Passage]:
        try:
            return source.passages()
        # Boundary: one broken source must not cost the Assistant every other guide.
        except Exception:
            logger.exception("assistant: a guide source cannot be read")
            return []

    @property
    def empty(self) -> bool:
        """Whether no guide was found (the pane then says so)."""
        return self._state().guides == 0

    def search(self, query: str, *, k: int) -> list[Hit]:
        """At most ``k`` passages for ``query``, best first, one per section."""
        return self._state().retriever.search(query, k=k)

    def pick(
        self,
        query: str,
        *,
        k: int,
        named: Sequence[str] = (),
        language: str = "en",
    ) -> list[Hit]:
        """The guide passages an answer to ``query`` is shown (:class:`PassagePicker`).

        Args:
            query: What retrieval searches for.
            k: How many.
            named: The guide keys the question names, which each get their best piece, as
                does each guide those pieces link to.
            language: The answer's language: a piece is shown in it where its page has it.
        """
        pool = Pool(self._state().retriever, k, tuple(named), links=True)
        return PassagePicker().pick(query, [pool], language=language)

    def stats(self, query: str) -> QueryStats:
        """How much of ``query`` the guides know about (see :class:`QueryStats`)."""
        state = self._state()
        index = state.retriever.index
        words = tuple(self._tokenizer.words(query))
        unique = list(dict.fromkeys(words))
        known = sum(index.idf(word) for word in unique if index.has(word))
        total = sum(
            index.idf(word) if index.has(word) else index.max_idf for word in unique
        )
        scores = index.scores(self._tokenizer.terms(query))
        return QueryStats(
            words=words,
            coverage=(known / total) if total else 0.0,
            top=scores[0][1] if scores else 0.0,
        )

    def passage(self, passage_id: str) -> Optional[Passage]:
        """The passage with ``passage_id``, or None."""
        return self._state().passages.get(passage_id)

    def section(self, ref: SourceRef) -> list[Passage]:
        """Every passage of ``ref``'s section, in every language (what a citation covers)."""
        return list(self._state().sections.get((ref.kind, ref.path, ref.section), []))

    def _state(self) -> _Built:
        """The built index, building it on first use (an empty one if nothing can be read)."""
        if self._built is None:
            self.ensure_built()
        return self._built if self._built is not None else _EMPTY


def _built(fingerprint: str, passages: list[Passage], tokenizer: Tokenizer) -> _Built:
    return _Built(
        fingerprint=fingerprint,
        retriever=LexicalRetriever(passages, tokenizer),
        passages={passage.id: passage for passage in passages},
        sections=_by_section(passages),
        guides=len({p.ref.path for p in passages}),
    )


def _by_section(
    passages: Sequence[Passage],
) -> dict[tuple[str, str, int], list[Passage]]:
    sections: dict[tuple[str, str, int], list[Passage]] = {}
    for passage in passages:
        key = (passage.ref.kind, passage.ref.path, passage.ref.section)
        sections.setdefault(key, []).append(passage)
    return sections


#: What a knowledge base answers before anything could be indexed.
_EMPTY = _built("", [], Tokenizer())
