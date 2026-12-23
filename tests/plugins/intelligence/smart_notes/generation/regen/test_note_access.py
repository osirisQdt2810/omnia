"""The main-thread hop a regeneration reads and writes through, when the profile closes."""

from __future__ import annotations

import time
from types import SimpleNamespace

import pytest

from omnia.core.system import anki_compat
from omnia.core.system.concurrency.shutdown import SHUTDOWN
from omnia.plugins.intelligence.smart_notes.generation.regen import NoteAccess


@pytest.fixture(autouse=True)
def reopened():
    SHUTDOWN.reopen()
    yield
    SHUTDOWN.reopen()


class TestTheHopWhenTheProfileCloses:
    def test_nothing_is_handed_over_once_it_is_closing(self, monkeypatch):
        handed: list = []
        monkeypatch.setattr(anki_compat, "run_on_main", handed.append)
        SHUTDOWN.cancel_all()

        with pytest.raises(anki_compat.CollectionClosedError):
            NoteAccess().on_main(lambda: 1)

        assert handed == []

    def test_a_wait_under_way_ends_at_once_rather_than_at_the_timeout(
        self, monkeypatch
    ):
        # The main thread never runs it (it is busy closing); the close is noticed in the wait.
        monkeypatch.setattr(
            anki_compat, "run_on_main", lambda _work: SHUTDOWN.cancel_all()
        )
        started = time.monotonic()

        with pytest.raises(anki_compat.CollectionClosedError):
            NoteAccess().on_main(lambda: 1, timeout=30.0)

        assert time.monotonic() - started < 5.0

    def test_a_short_timeout_is_a_timeout(self, monkeypatch):
        monkeypatch.setattr(anki_compat, "run_on_main", lambda _work: None)

        with pytest.raises(TimeoutError):
            NoteAccess().on_main(lambda: 1, timeout=0.05)


class TestAReadWithNoCollection:
    def test_says_the_collection_is_closed_instead_of_an_attribute_error(
        self, monkeypatch
    ):
        monkeypatch.setattr(anki_compat, "run_on_main", lambda work: work())
        monkeypatch.setattr(
            anki_compat, "main_window", lambda: SimpleNamespace(col=None)
        )

        with pytest.raises(anki_compat.CollectionClosedError):
            NoteAccess().read(1)
