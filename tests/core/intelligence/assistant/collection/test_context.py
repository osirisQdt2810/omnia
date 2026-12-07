"""One question's reads of the collection: through the reader, once, and never fatal."""

from __future__ import annotations

from omnia.core.intelligence.assistant.collection import CollectionContext
from tests.core.intelligence.assistant.collection.stub_view import (
    REGISTRY,
    StubRepo,
    StubView,
)


def _context(view=None, *, fail=False, include_cards=False):
    view = view or StubView()
    reads = []

    def read(fn):
        reads.append(fn)
        if fail:
            raise TimeoutError("the collection read did not finish in time")
        return fn(view)

    context = CollectionContext.create(
        read,
        repo=StubRepo(("typing",)),
        registry=REGISTRY,
        include_cards=include_cards,
    )
    return context, view, reads


class TestMentions:
    def test_names_are_read_once_and_matched_locally(self):
        context, view, _ = _context()

        assert context.mentions("Is my Longman Picture deck too big?") == 1
        assert context.mentions("And Spanish Verbs?") == 1
        assert view.calls.count("names") == 1

    def test_a_failed_read_counts_nothing(self):
        context, _, _ = _context(fail=True)

        assert context.mentions("Is my Longman Picture deck too big?") == 0


class TestSnapshot:
    def test_read_once_per_question(self):
        context, _, reads = _context()

        first = context.snapshot("Longman Picture deck?")
        second = context.snapshot("Longman Picture deck?")

        assert first is second and len(reads) == 1

    def test_a_failed_read_costs_the_facts_not_the_answer(self):
        context, _, _ = _context(fail=True)

        assert context.snapshot("Longman Picture deck?") is None

    def test_the_size_follows_the_budget(self):
        context, _, _ = _context()
        context.set_max_chars(300)

        assert len(context.snapshot("Longman Picture deck?").text()) <= 300

    def test_card_contents_follow_the_switch(self):
        from tests.core.intelligence.assistant.collection.stub_view import REVIEWING

        off, _, _ = _context(StubView(card=REVIEWING))
        on, _, _ = _context(StubView(card=REVIEWING), include_cards=True)

        assert "Fields of" not in off.snapshot("What does this card say?").text()
        assert "Fields of" in on.snapshot("What does this card say?").text()
