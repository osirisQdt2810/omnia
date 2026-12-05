"""The learner's collection, as one question may read it: read-only, on the collection thread.

The answer's worker asks two things of it, and only while the learner shares their collection
("Use my collection"):

1. :meth:`CollectionContext.mentions`, before the scope guard decides: how many of the
   learner's deck and note type names the question uses, so "Why is Longman Picture so slow?"
   reads as a question about Anki. The names never leave the computer.
2. :meth:`CollectionContext.snapshot`, once the question is in scope: the facts the model is
   sent (:class:`~.snapshot_builder.SnapshotBuilder`), read once per question and kept.

Both reads go through ``read``: ``anki_compat.query_collection_and_wait`` around an
:class:`~.anki_view.AnkiCollectionView` in the add-on, so a query runs on Anki's collection
thread and never on the Qt main thread; a stub view in a test. A read that fails or times out is
logged and costs only the collection facts: the question is still answered from the guides.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any, Optional, TypeVar

from omnia.core.assistant.collection.applicability import FeatureApplicability
from omnia.core.assistant.collection.collection_view import (
    CollectionNames,
    CollectionView,
)
from omnia.core.assistant.collection.name_resolver import NameResolver
from omnia.core.assistant.collection.snapshot import CollectionSnapshot
from omnia.core.assistant.collection.snapshot_builder import SnapshotBuilder
from omnia.core.assistant.retrieval.tokenizer import Tokenizer
from omnia.core.logging import get_logger

logger = get_logger("assistant")

T = TypeVar("T")
#: Runs a read against the collection's view where the collection may be read.
Reader = Callable[[Callable[[CollectionView], Any]], Any]


class CollectionContext:
    """One question's reads of the collection (see the module docstring).

    Args:
        read: Runs ``fn(view)`` where the collection may be read; returns its result.
        builder: Gathers and composes the facts.
        include_cards: The learner allows card field contents ("Include card contents").
    """

    def __init__(
        self, read: Reader, builder: SnapshotBuilder, *, include_cards: bool = False
    ) -> None:
        self._read = read
        self._builder = builder
        self._include_cards = include_cards
        self._names: Optional[CollectionNames] = None
        self._snapshots: dict[str, Optional[CollectionSnapshot]] = {}

    @classmethod
    def create(
        cls,
        read: Reader,
        *,
        repo: Any,
        registry: Mapping[str, type[Any]],
        graders: Callable[[], Sequence[Any]] = tuple,
        include_cards: bool = False,
        max_chars: int = 2000,
        tokenizer: Optional[Tokenizer] = None,
    ) -> CollectionContext:
        """The context as the add-on wires it (the registry's features, the grading order)."""
        builder = SnapshotBuilder(
            NameResolver(tokenizer or Tokenizer()),
            FeatureApplicability(repo, registry, graders),
            max_chars=max_chars,
        )
        return cls(read, builder, include_cards=include_cards)

    @property
    def include_cards(self) -> bool:
        """Whether card field contents may be read."""
        return self._include_cards

    def mentions(self, question: str) -> int:
        """How many deck and note type names ``question`` uses (0 when unreadable)."""
        names = self._read_names()
        return self._builder.resolver.mentions(
            question, [*names.decks, *names.note_types]
        )

    def snapshot(self, question: str) -> Optional[CollectionSnapshot]:
        """The facts sent with ``question``, read once (None when they cannot be read)."""
        if question not in self._snapshots:
            self._snapshots[question] = self._build(question)
        return self._snapshots[question]

    def set_max_chars(self, max_chars: int) -> None:
        """How much the block may hold (the answer's budget decides)."""
        self._builder.max_chars = max_chars

    # --- reads ------------------------------------------------------------------------------
    def _read_names(self) -> CollectionNames:
        if self._names is None:
            try:
                self._names = self._read(lambda view: view.names())
            # Boundary: names that cannot be read leave the guard to the guides' words.
            except Exception:
                logger.exception("assistant: could not read the collection's names")
                self._names = CollectionNames()
        return self._names

    def _build(self, question: str) -> Optional[CollectionSnapshot]:
        include = self._include_cards
        try:
            gathered = self._read(
                lambda view: self._builder.gather(view, question, include_cards=include)
            )
            snapshot = self._builder.compose(gathered)
        # Boundary: a collection that cannot be read costs its facts, never the answer.
        except Exception:
            logger.exception("assistant: could not read the collection")
            return None
        logger.info(
            "assistant: collection facts, %d lines, %d chars, truncated=%s",
            len(snapshot.lines),
            len(snapshot.text()),
            snapshot.truncated,
        )
        return snapshot
