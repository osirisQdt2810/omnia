"""The learner's collection, as one question may read it: read-only, on the collection thread.

The answer's worker asks two things of it, and only while the learner shares their collection
("Use my collection"):

1. :meth:`CollectionContext.mentions`, before the scope guard decides: how many of the
   learner's deck and note type names the question uses, so "Why is Longman Picture so slow?"
   reads as a question about Anki. The names never leave the computer.
2. :meth:`CollectionContext.snapshot`, once the question is in scope: the facts the model is
   sent (:class:`~.snapshot_builder.SnapshotBuilder`), read once per question and kept.
3. :meth:`CollectionContext.pools`, once the question is in scope: the learner's card templates
   and notes to pick passages from (ADR-069), from the window's
   :class:`~..knowledge.retrieval.collection_index.CollectionIndex`, refreshed first.
   Templates when the question names a note type or card template, or asks about a
   template's sides; notes only when the learner allows card contents AND the question
   names a note type or asks about a card's contents.

Both reads go through ``read``: ``anki_compat.query_collection_and_wait`` around an
:class:`~.anki_view.AnkiCollectionView` in the add-on, so a query runs on Anki's collection
thread and never on the Qt main thread; a stub view in a test. A read that fails or times out is
logged and costs only the collection facts: the question is still answered from the guides.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from itertools import pairwise
from typing import Any, Optional, TypeVar

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.assistant.collection.applicability import (
    FeatureApplicability,
)
from omnia.core.intelligence.assistant.collection.name_resolver import NameResolver
from omnia.core.intelligence.assistant.collection.snapshot import CollectionSnapshot
from omnia.core.intelligence.assistant.collection.snapshot_builder import (
    SnapshotBuilder,
)
from omnia.core.intelligence.assistant.collection.view import (
    CollectionNames,
    CollectionView,
)
from omnia.core.intelligence.assistant.knowledge.passage import Passage
from omnia.core.intelligence.assistant.knowledge.retrieval.collection_index import (
    CollectionIndex,
)
from omnia.core.intelligence.assistant.knowledge.retrieval.picker import Pool
from omnia.core.intelligence.assistant.knowledge.retrieval.tokenizer import Tokenizer

logger = get_logger("assistant")

T = TypeVar("T")
#: Runs a read against the collection's view where the collection may be read.
Reader = Callable[[Callable[[CollectionView], Any]], Any]
#: Words and word pairs that ask what a card template shows: English folded, Vietnamese with
#: its accents (folded, "mẫu thẻ", template, is "màu thẻ", card colour). Never "front", "back"
#: or "mẫu" alone: "go back" would send templates to the model for nothing.
_TEMPLATE_WORDS = frozenset({"template", "styling", "css", "html"})
_TEMPLATE_PAIRS = frozenset(
    {
        "front+side",
        "back+side",
        "card+front",
        "card+back",
        "card+type",
        "mặt+trước",
        "mặt+sau",
        "mẫu+thẻ",
        "loại+thẻ",
        "giao+diện",
    }
)


class CollectionContext:
    """One question's reads of the collection (see the module docstring).

    Args:
        read: Runs ``fn(view)`` where the collection may be read; returns its result.
        builder: Gathers and composes the facts.
        include_cards: The learner allows card field contents ("Include card contents").
        index: The window's template and note index (none: no templates or notes).
    """

    #: How many template and note passages one answer may be shown.
    TEMPLATE_PASSAGES = 2
    NOTE_PASSAGES = 2

    def __init__(
        self,
        read: Reader,
        builder: SnapshotBuilder,
        *,
        include_cards: bool = False,
        index: Optional[CollectionIndex] = None,
    ) -> None:
        self._read = read
        self._builder = builder
        self._include_cards = include_cards
        self._index = index
        self._indexed: set[bool] = set()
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
        index: Optional[CollectionIndex] = None,
    ) -> CollectionContext:
        """The context as the add-on wires it (the registry's features, the grading order)."""
        builder = SnapshotBuilder(
            NameResolver(tokenizer or Tokenizer()),
            FeatureApplicability(repo, registry, graders),
            max_chars=max_chars,
        )
        return cls(read, builder, include_cards=include_cards, index=index)

    @property
    def include_cards(self) -> bool:
        """Whether the learner lets the Assistant read their cards' contents."""
        return self._include_cards

    @property
    def resolver(self) -> NameResolver:
        """Finds the deck and note type names a question or a tool's argument means."""
        return self._builder.resolver

    def read(self, fn: Callable[[CollectionView], T]) -> T:
        """``fn(view)`` where the collection may be read (the agent's tools, ADR-070).

        Raises:
            Exception: Whatever the read raised (the caller decides what a failure costs).
        """
        return self._read(fn)  # type: ignore[no-any-return]

    def names(self) -> CollectionNames:
        """Every deck and note type name (read once; empty when unreadable)."""
        return self._read_names()

    def templates(self, written: str) -> tuple[tuple[str, ...], list[Passage]]:
        """The note types ``written`` names (a note type, or a card template's name), and
        their templates' passages: each side and the styling, as the index holds them.
        """
        index = self._index
        if index is None:
            return (), []
        self._refresh(index, notes=False)
        kinds = index.note_types()
        name = self.resolver.best(written, kinds)
        if name is None:
            return (), []
        named = kinds[name]
        return named, index.templates_of(named)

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

    def pools(self, question: str) -> list[Pool]:
        """The template and note pools ``question`` may be answered from (see the module
        docstring); none when nothing in it asks about them."""
        index = self._index
        if index is None:
            return []
        self._refresh(index, notes=False)
        if not self._include_cards:
            index.forget_notes()
        names = index.note_types()
        found = self._builder.resolver.find(question, names, limit=3)
        named = tuple(dict.fromkeys(kind for name in found for kind in names[name]))
        tokenizer = self._builder.resolver.tokenizer
        words = tokenizer.folded_words(question)
        typed = tokenizer.words(question)
        pairs = {f"{a}+{b}" for seq in (words, typed) for a, b in pairwise(seq)}
        pools = []
        if named or _TEMPLATE_WORDS.intersection(words) or _TEMPLATE_PAIRS & pairs:
            pools.append(index.template_pool(self.TEMPLATE_PASSAGES, named))
        if self._include_cards and (
            named or SnapshotBuilder.asks_card_contents(question)
        ):
            # Notes are read only now that a question wants them.
            self._refresh(index, notes=True)
            pools.append(index.note_pool(self.NOTE_PASSAGES, named))
        return pools

    def _refresh(self, index: CollectionIndex, *, notes: bool) -> None:
        """Bring the index up to date, once per question and kind (a failure costs only it)."""
        if notes in self._indexed:
            return
        self._indexed.add(notes)
        try:
            reads = self._read(lambda view: index.gather(view, notes=notes))
            index.apply(reads)
        # Boundary: an unreadable collection costs its templates and notes, never the answer.
        except Exception:
            logger.exception("assistant: could not refresh the collection index")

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
