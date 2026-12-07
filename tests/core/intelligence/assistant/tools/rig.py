"""What the agent's tool tests share: a ledger, a collection over the stub view, the corpus."""

from __future__ import annotations

from typing import Optional

from omnia.core.intelligence.assistant.answering.prompting import SourceLedger
from omnia.core.intelligence.assistant.collection import (
    CollectionContext,
    CollectionIndex,
)
from omnia.core.intelligence.assistant.knowledge.retrieval import Tokenizer
from tests.core.intelligence.assistant.collection.stub_view import (
    RESILIENT,
    StubRepo,
    StubView,
)


def ledger(knowledge=None, *, first: int = 5) -> SourceLedger:
    """A question's ledger whose next marker is ``S{first}`` (the pack holds S1..)."""
    section = knowledge.section if knowledge is not None else (lambda ref: [])
    return SourceLedger(section, cut=1500, first=first)


def collection(
    *, include_cards: bool = True, view: Optional[StubView] = None
) -> CollectionContext:
    """A question's collection reads over ``view`` (the stub, with "resilient" in it)."""
    if view is None:
        view = StubView()
        view.note_table[603] = RESILIENT
    return CollectionContext.create(
        lambda fn: fn(view),
        repo=StubRepo(),
        registry={},
        include_cards=include_cards,
        index=CollectionIndex(Tokenizer()),
    )
