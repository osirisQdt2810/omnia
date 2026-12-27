"""Tape & Notebook started and stopped, and what a card is told of itself."""

from __future__ import annotations

import types

import pytest

from omnia.core.system import anki_compat
from omnia.plugins.samples.sample import TapeNotebookFeature
from omnia.plugins.samples.sample.dictation_notebook.tape.config import (
    TapeNotebookNoteType,
    TapeNotebookSettings,
)
from omnia.plugins.samples.sample.scope import FeatureScope


@pytest.fixture
def started(monkeypatch):
    """Starts the feature with one entry; returns what a card of the note type is told."""
    handlers: dict = {}
    ctx = types.SimpleNamespace(
        web=types.SimpleNamespace(
            add_handler=lambda owner, op, run: handlers.update({(owner, op): run}),
            remove=lambda _owner: handlers.clear(),
        )
    )
    monkeypatch.setattr(anki_compat, "card_note_type_name", lambda card: card.kind)
    feature = TapeNotebookFeature()

    def start(answers=(), **entry):
        monkeypatch.setattr(anki_compat, "card_answers", lambda _card: answers)
        entries = {"Tapes": TapeNotebookNoteType(enabled=True, **entry)}
        feature.attach(ctx, FeatureScope(TapeNotebookSettings(), entries))

        def told(kind="Tapes"):
            card = types.SimpleNamespace(id=1, kind=kind)
            return TapeNotebookFeature._facts._on_card_will_show(
                "", card, "reviewQuestion"
            )

        return told

    start.handlers = handlers
    yield start
    feature.detach(ctx)


class TestTheFeature:
    def test_it_starts_and_leaves_nothing_behind(self, started):
        hook = anki_compat.gui_hooks().card_will_show
        before = hook.count()

        started()
        started()
        assert hook.count() == before + 1
        assert list(started.handlers) == [("tape_notebook", "settings")]

    def test_a_card_that_was_good_asks_every_word(self, started):
        assert '"known": true' in started((1, 3))()
        assert '"known": false' in started((3, 1))()
        assert '"known": false' in started(())()

    def test_not_when_the_learner_wants_the_same_work_each_time(self, started):
        assert '"known": false' in started((3,), more_words=False)()

    def test_another_note_type_is_told_nothing(self, started):
        assert started((3,))("Basic") == ""
