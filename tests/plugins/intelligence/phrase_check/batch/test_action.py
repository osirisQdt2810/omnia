"""The Browser's "Fix phrases…" from the press to the summary, with Anki's ops faked."""

from __future__ import annotations

import pytest

from omnia.core.system import anki_compat
from omnia.plugins.intelligence.phrase_check.batch import (
    FixPhrasesAction,
    FixRun,
    NoteSnapshot,
)
from omnia.plugins.intelligence.phrase_check.batch import action as action_module
from omnia.plugins.intelligence.phrase_check.fixing import RuleBook
from omnia.plugins.intelligence.phrase_check.wording.correction import parse


class _Browser:
    def __init__(self, ids):
        self._ids = ids

    def selectedNotes(self):
        return self._ids


@pytest.fixture
def ops(monkeypatch):
    """Runs every background and collection op inline, and records what was said."""
    seen: dict = {"said": [], "background": [], "collection": []}

    def background(op, *, on_success, on_failure=None, **kwargs):
        seen["background"].append(kwargs)
        on_success(op())

    def collection(op, *, on_success=None, **kwargs):
        seen["collection"].append(op)
        on_success(op("col"))

    monkeypatch.setattr(anki_compat, "run_in_background", background)
    monkeypatch.setattr(anki_compat, "run_collection_op", collection)
    monkeypatch.setattr(anki_compat, "progress_was_cancelled", lambda: False)
    monkeypatch.setattr(anki_compat, "run_on_main", lambda callback: None)
    monkeypatch.setattr(
        FixPhrasesAction,
        "_say",
        staticmethod(lambda b, text: seen["said"].append(text)),
    )
    return seen


def _run():
    rules = RuleBook(
        [{"note_type": "Basic", "source_field": "Sentence", "dest_field": "Fixed"}]
    )
    return FixRun(
        rules,
        lambda s: parse({"rewritten": s.replace("has", "have")}, original=s),
    )


class TestThePress:
    def test_nothing_selected_says_so(self, ops):
        FixPhrasesAction(_run()).start(_Browser([]))

        assert "select the notes" in ops["said"][0]
        assert ops["background"] == []

    def test_no_rule_for_the_note_types_says_where_to_add_one(self, ops, monkeypatch):
        monkeypatch.setattr(
            FixPhrasesAction,
            "snapshots",
            staticmethod(lambda ids: [NoteSnapshot(1, "Cloze", {"Text": "x"})]),
        )
        FixPhrasesAction(_run()).start(_Browser([1]))

        assert "Phrase Check" in ops["said"][0]
        assert len(ops["background"]) == 1  # the read only, no check

    def test_the_check_runs_off_the_collection_and_writes_once(self, ops, monkeypatch):
        monkeypatch.setattr(
            FixPhrasesAction,
            "snapshots",
            staticmethod(
                lambda ids: [
                    NoteSnapshot(n, "Basic", {"Sentence": "I has", "Fixed": ""})
                    for n in ids
                ]
            ),
        )
        written: list = []

        class _Writer:
            def __init__(self, fixes, label):
                self.fixes, self.written, self.stale = fixes, len(fixes), 0

            def write(self, col):
                written.append(self.fixes)

        monkeypatch.setattr(action_module, "FixWriter", _Writer)

        FixPhrasesAction(_run()).start(_Browser([1, 2]))

        assert ops["background"][1]["uses_collection"] is False
        assert len(ops["collection"]) == 1 and len(written[0]) == 2
        assert "2 changed, 0 skipped, 0 failed" in ops["said"][0]


class TestAProfileClose:
    def test_stops_the_check_at_the_next_note_and_writes_nothing(
        self, ops, monkeypatch
    ):
        from omnia.core.system.concurrency import shutdown

        registry = shutdown.ShutdownRegistry()
        monkeypatch.setattr(action_module, "SHUTDOWN", registry)
        monkeypatch.setattr(
            FixPhrasesAction,
            "snapshots",
            staticmethod(
                lambda ids: [
                    NoteSnapshot(n, "Basic", {"Sentence": "I has", "Fixed": ""})
                    for n in ids
                ]
            ),
        )
        asked: list[str] = []

        def checker(sentence):
            asked.append(sentence)
            registry.cancel_all()  # the profile closes while the first note is checked
            return parse(
                {"rewritten": sentence.replace("has", "have")}, original=sentence
            )

        rules = RuleBook(
            [{"note_type": "Basic", "source_field": "Sentence", "dest_field": "Fixed"}]
        )

        FixPhrasesAction(FixRun(rules, checker)).start(_Browser([1, 2, 3]))

        assert len(asked) == 1  # the other notes were never sent to the model
        assert ops["collection"] == []  # nothing written on the way out
        assert ops["said"] == []
