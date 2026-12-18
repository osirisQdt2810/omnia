"""``deck_stats``: one deck's numbers — its cards by state, today's counts, its retention (ADR-070).

The deck is found by the name the model gives, however written (:meth:`NameResolver.best`: case,
accents, a subdeck's last part, a small typo). Its subdecks count with it, as Anki counts them.
One passage, kind ``deck``, keyed by the deck's name (its chip offers Browse on it)::

    Deck "English" and its 2 subdecks
    Today: 5 new, 2 learning, 31 review due
    Cards: 820 — 120 new, 4 learning, 690 review, 6 relearning; 12 suspended, 0 buried
    Review retention, last 30 days: 91% (455 of 500 review answers were not Again)
    Options preset "Default": 20 new a day, 200 reviews a day, desired retention 0.90; FSRS on

Aggregate counts only: no card's content, no review log line.

Pure: no ``aqt``/``anki``; the reads go through the question's ``CollectionContext``.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, ClassVar, Optional

from omnia.core.intelligence.assistant.agent import ToolResult
from omnia.core.intelligence.assistant.answering.prompting.source_ledger import (
    SourceLedger,
)
from omnia.core.intelligence.assistant.collection.context import CollectionContext
from omnia.core.intelligence.assistant.collection.snapshot import quoted
from omnia.core.intelligence.assistant.collection.view import (
    CollectionView,
    DeckOptions,
    DeckRow,
)
from omnia.core.intelligence.assistant.knowledge.passage import Passage, SourceRef
from omnia.core.intelligence.assistant.tools.contract import AssistantTool
from omnia.core.language.i18n import Text


@dataclass(frozen=True)
class _DeckReads:
    """One deck's reads, made on the collection thread."""

    deck: DeckRow
    subdecks: int
    states: Mapping[str, int]
    options: Optional[DeckOptions]
    retention: tuple[int, int]
    fsrs: bool


class DeckStatsTool(AssistantTool):
    """Reads one deck's numbers (see the module docstring).

    Args:
        ledger: The question's sources.
        collection: The question's reads of the collection.
    """

    name = "deck_stats"
    description = (
        "One deck's numbers: its cards by state (new, learning, review, suspended), what is "
        "due today, its review retention over the last 30 days, and its options preset."
    )
    parameters: ClassVar[Mapping[str, Any]] = {
        "type": "object",
        "properties": {
            "deck": {"type": "string", "description": "The deck's name."},
        },
        "required": ["deck"],
    }
    progress = Text("Reading the numbers of {deck}…", "Đang đọc số liệu của {deck}…")
    #: The days the retention is measured over.
    DAYS: ClassVar[int] = 30

    def __init__(self, ledger: SourceLedger, collection: CollectionContext) -> None:
        super().__init__(ledger)
        self._collection = collection

    def run(self, arguments: Mapping[str, Any]) -> ToolResult:
        """The named deck's numbers, or why there are none."""
        written = str(arguments["deck"])
        name = self._collection.resolver.best(written, self._collection.names().decks)
        if name is None:
            return ToolResult.failure(
                f"no deck is called {quoted(written)}; call list_decks for their names"
            )
        reads = self._collection.read(lambda view: self._gather(view, name))
        if reads is None:
            return ToolResult.failure(f"the deck {quoted(name)} cannot be read")
        passage = Passage(
            id=f"deck:{name}",
            ref=SourceRef("deck", name, name, 0, name, name),
            language="",
            text=self._text(reads),
        )
        return self.cite([passage], cut=len(passage.text))

    def _gather(self, view: CollectionView, name: str) -> Optional[_DeckReads]:
        decks = list(view.decks())
        deck = next((d for d in decks if d.name == name), None)
        if deck is None:
            return None
        under = [d for d in decks if d.name.startswith(f"{name}::")]
        ids = [deck.id, *(d.id for d in under)]
        return _DeckReads(
            deck=deck,
            subdecks=len(under),
            states=dict(view.card_states(ids)),
            options=view.deck_options(deck.id),
            retention=view.review_retention(ids, self.DAYS),
            fsrs=view.fsrs(),
        )

    def _text(self, reads: _DeckReads) -> str:
        deck, states = reads.deck, reads.states
        title = f"Deck {quoted(deck.name)}"
        if reads.subdecks:
            title += f" and its {reads.subdecks} subdecks"
        lines = [
            title,
            f"Today: {deck.new} new, {deck.learning} learning, {deck.review} review due",
            "Cards: {total} — {new} new, {learning} learning, {review} review, "
            "{relearning} relearning; {suspended} suspended, {buried} buried".format(
                total=sum(states.get(k, 0) for k in _STATES),
                **{k: states.get(k, 0) for k in _STATES},
            ),
            self._retention(reads.retention),
        ]
        options = self._options(reads.options, reads.fsrs)
        if options:
            lines.append(options)
        return "\n".join(lines)

    def _retention(self, counts: tuple[int, int]) -> str:
        passed, answered = counts
        if not answered:
            return f"Review retention, last {self.DAYS} days: no review answers"
        return (
            f"Review retention, last {self.DAYS} days: {passed / answered:.0%} "
            f"({passed} of {answered} review answers were not Again)"
        )

    @staticmethod
    def _options(options: Optional[DeckOptions], fsrs: bool) -> str:
        if options is None:
            return ""
        if options.filtered:
            return "A filtered deck (its cards keep their home decks' options)"
        parts = [
            f"{options.new_per_day} new a day",
            f"{options.reviews_per_day} reviews a day",
        ]
        if options.desired_retention:
            parts.append(f"desired retention {options.desired_retention:.2f}")
        return (
            f"Options preset {quoted(options.preset)}: {', '.join(parts)}; "
            f"FSRS {'on' if fsrs else 'off'}"
        )


#: The card states a deck's total adds up (Anki counts a suspended or buried card there, not
#: under its type).
_STATES: Sequence[str] = (
    "new",
    "learning",
    "review",
    "relearning",
    "suspended",
    "buried",
)
