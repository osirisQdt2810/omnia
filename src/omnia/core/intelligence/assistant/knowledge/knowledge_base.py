"""The Assistant's indexes: the guides, and the code, each rebuilt only when its sources changed.

Two corpora, indexed apart (ADR-069):

* **the guides** (the bundled guides and the samples' study guides): what the scope guard
  measures a question against (:meth:`KnowledgeBase.stats`), the sections offered when there is
  no answer (:meth:`KnowledgeBase.search`), and an answer's guide passages;
* **the code** (Omnia's own, and the companion repositories' from the build's bundle): an
  answer's code passages. Never part of the guard's measure: code's vocabulary covers nearly any
  question ("router", "server", "file"), and the guard's thresholds were measured on the
  guides' (ADR-018). Indexed without word pairs, which in code cost about 100 MB.

Each time the pane opens, each corpus's fingerprints are compared (a file's path, size and
modification time; the sample guides' text); only a change rebuilds that corpus, off the main
thread. The guides index in well under a second; Omnia's code (some 9,000 pieces) in about two.

Thread-safe: built and searched from worker threads, each corpus's state swapped in one
assignment.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

import threading
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Optional, Protocol

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.assistant.knowledge.passage import Passage, SourceRef
from omnia.core.intelligence.assistant.knowledge.retrieval.lexical import (
    LexicalRetriever,
)
from omnia.core.intelligence.assistant.knowledge.retrieval.picker import Pool
from omnia.core.intelligence.assistant.knowledge.retrieval.retriever import Hit
from omnia.core.intelligence.assistant.knowledge.retrieval.tokenizer import Tokenizer

logger = get_logger("assistant")


class KnowledgeSource(Protocol):
    """Where passages come from (:class:`~.sources.guides.GuideSource`, the sample guides, code)."""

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
    """One corpus's index, its passages by id and by section, and how many pages it read."""

    fingerprint: str
    retriever: LexicalRetriever
    passages: dict[str, Passage]
    sections: dict[tuple[str, str, int], list[Passage]]
    pages: int

    @classmethod
    def of(
        cls,
        fingerprint: str,
        passages: list[Passage],
        tokenizer: Tokenizer,
        pairs: bool = True,
    ) -> _Built:
        """``passages`` indexed."""
        sections: dict[tuple[str, str, int], list[Passage]] = {}
        for passage in passages:
            key = (passage.ref.kind, passage.ref.path, passage.ref.section)
            sections.setdefault(key, []).append(passage)
        return cls(
            fingerprint=fingerprint,
            retriever=LexicalRetriever(passages, tokenizer, pairs=pairs),
            passages={passage.id: passage for passage in passages},
            sections=sections,
            pages=len({p.ref.path for p in passages}),
        )


class _Corpus:
    """One set of sources and its index, rebuilt when a fingerprint changes."""

    def __init__(
        self,
        name: str,
        sources: Sequence[KnowledgeSource],
        tokenizer: Tokenizer,
        *,
        pairs: bool,
    ) -> None:
        self.name = name
        self._sources = list(sources)
        self._tokenizer = tokenizer
        self._pairs = pairs
        self._built: Optional[_Built] = None
        self._lock = threading.Lock()

    def ensure_built(self) -> bool:
        with self._lock:
            fingerprint = "|".join(self._fingerprint(s) for s in self._sources)
            if self._built is not None and self._built.fingerprint == fingerprint:
                return False
            passages = [p for source in self._sources for p in self._passages(source)]
            self._built = _Built.of(fingerprint, passages, self._tokenizer, self._pairs)
            logger.info(
                "assistant: indexed %d %s passages from %d pages",
                len(passages),
                self.name,
                self._built.pages,
            )
            return True

    def state(self) -> _Built:
        """The built index, building it on first use (an empty one if nothing can be read)."""
        if self._built is None:
            self.ensure_built()
        return self._built if self._built is not None else _EMPTY

    @staticmethod
    def _fingerprint(source: KnowledgeSource) -> str:
        try:
            return source.fingerprint()
        # Boundary: an unreadable source has no fingerprint; it is read again next time.
        except Exception:
            logger.exception("assistant: a knowledge source cannot be read")
            return "unreadable"

    @staticmethod
    def _passages(source: KnowledgeSource) -> list[Passage]:
        try:
            return source.passages()
        # Boundary: one broken source must not cost the Assistant every other one.
        except Exception:
            logger.exception("assistant: a knowledge source cannot be read")
            return []


class KnowledgeBase:
    """The guides' and the code's passages, indexed for search.

    Args:
        sources: The guides, the sample guides.
        tokenizer: How a passage and a question become terms.
        code: Source code (Omnia's, the companion repositories'); none by default.
    """

    def __init__(
        self,
        sources: Sequence[KnowledgeSource],
        tokenizer: Tokenizer,
        *,
        code: Sequence[KnowledgeSource] = (),
    ) -> None:
        self._tokenizer = tokenizer
        self._guides = _Corpus("guide", sources, tokenizer, pairs=True)
        self._code = _Corpus("code", code, tokenizer, pairs=False)

    @property
    def tokenizer(self) -> Tokenizer:
        """How text becomes terms here (the guard and the audit use the same)."""
        return self._tokenizer

    def ensure_built(self) -> bool:
        """Build the indexes, or rebuild one whose sources changed. Off the main thread.

        A source that cannot be read (a guide the system refuses, a capability that fails)
        contributes nothing and is logged; the others are still indexed. Never raises.

        Returns:
            True when either was (re)built, False when both were already current.
        """
        guides = self._guides.ensure_built()
        code = self._code.ensure_built()
        return guides or code

    @property
    def empty(self) -> bool:
        """Whether no guide was found (the pane then says so)."""
        return self._guides.state().pages == 0

    def search(self, query: str, *, k: int) -> list[Hit]:
        """At most ``k`` guide passages for ``query``, best first, one per section."""
        return self._guides.state().retriever.search(query, k=k)

    def guide_pool(self, k: int, named: Sequence[str] = ()) -> Pool:
        """The guides as a pool to pick from: ``named`` guides first, and the guides they link."""
        return Pool(self._guides.state().retriever, k, tuple(named), links=True)

    def code_pool(self, k: int, named: Sequence[str] = ()) -> Pool:
        """The code as a pool to pick from: the ``named`` folders first."""
        return Pool(self._code.state().retriever, k, tuple(named))

    def stats(self, query: str) -> QueryStats:
        """How much of ``query`` the guides know about (see :class:`QueryStats`)."""
        index = self._guides.state().retriever.index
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

    def passage(self, passage_id: str, language: str = "") -> Optional[Passage]:
        """The guide or code passage with ``passage_id``, or None; in ``language`` when its
        page has that translation (a follow-up asked in the other language)."""
        for corpus in (self._guides, self._code):
            state = corpus.state()
            found = state.passages.get(passage_id)
            if found is not None:
                shown = state.retriever.variant(found, language) if language else None
                return shown or found
        return None

    def rarity(self, word: str) -> float:
        """How rare ``word`` (as :meth:`Tokenizer.words` gives it) is in the guides: its idf,
        the most a word can weigh when no guide uses it (how much sharing a word says,
        :mod:`..answering.follow_up`)."""
        return self._guides.state().retriever.index.idf(word)

    def section(self, ref: SourceRef) -> list[Passage]:
        """Every passage of ``ref``'s section, in every language (what a citation covers)."""
        key = (ref.kind, ref.path, ref.section)
        corpus = self._code if ref.kind == "code" else self._guides
        return list(corpus.state().sections.get(key, []))


#: What a corpus answers before anything could be indexed.
_EMPTY = _Built.of("", [], Tokenizer())
