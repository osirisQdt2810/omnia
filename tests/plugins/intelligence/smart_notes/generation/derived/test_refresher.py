"""The background refresh of a note type's derived fields, driven with Anki faked out."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from omnia.core.system import anki_compat
from omnia.core.system.concurrency.progress import JobTracker
from omnia.plugins.intelligence.smart_notes.config import (
    FieldDep,
    FieldToolConfig,
    SmartNotesFieldConfig,
    SmartNotesNoteTypeConfig,
    SmartNotesSettings,
)
from omnia.plugins.intelligence.smart_notes.engine.generators import GenerationResult
from omnia.plugins.intelligence.smart_notes.generation.derived import (
    DerivedFieldRefresher,
)

_PICK = SmartNotesFieldConfig(
    field="Pick",
    type="text",
    enabled=True,
    tools=[FieldToolConfig(tool="cloze", params={"sentence_field": "Synonyms"})],
    depends_on=[FieldDep(field="Synonyms", recompute=True)],
)


def _settings(*rows):
    return SmartNotesSettings(
        note_types=[
            SmartNotesNoteTypeConfig(
                note_type="Vocab", base_field="Word", fields=list(rows)
            )
        ]
    )


class _Service:
    """Picks the first listed synonym, as the real picker would."""

    def generate_note(self, config, fields, **_kwargs):
        rule = SimpleNamespace(target_field="Pick")
        first = fields["Synonyms"].split(",")[0].strip()
        return [(rule, GenerationResult("text", text=first))], [], []


class _Notes:
    def __init__(self, notes):
        self._notes = notes

    def read(self, note_id):
        return SimpleNamespace(
            note_id=note_id, fields=dict(self._notes[note_id]), deck_ids=[1]
        )


@pytest.fixture
def anki(monkeypatch):
    """Anki's thread and collection seams, run inline; what was shown and written is kept."""
    seen = SimpleNamespace(tooltips=[], ops=[], retries=[], queries=[])

    def run_in_background(op, *, on_success, on_failure=None, **_kw):
        on_success(op())

    def run_collection_op(op, *, on_success=None, on_failure=None, **_kw):
        seen.ops.append(op)
        on_success(None)

    def find_note_ids(query):
        seen.queries.append(query)
        return [1, 2]

    monkeypatch.setattr(anki_compat, "run_in_background", run_in_background)
    monkeypatch.setattr(anki_compat, "run_collection_op", run_collection_op)
    monkeypatch.setattr(anki_compat, "find_note_ids", find_note_ids)
    monkeypatch.setattr(
        anki_compat,
        "show_tooltip",
        lambda text, period_ms=None: seen.tooltips.append(text),
    )
    monkeypatch.setattr(
        anki_compat, "single_shot", lambda ms, callback: seen.retries.append(ms)
    )
    return seen


def _refresher(settings, notes, tracker=None):
    refresher = DerivedFieldRefresher(
        lambda: settings, _Service(), tracker or JobTracker()
    )
    refresher._notes = _Notes(notes)
    return refresher


class TestARefresh:
    def test_writes_only_the_notes_whose_pick_changed_in_one_op(self, anki):
        notes = {
            1: {"Word": "glad", "Synonyms": "cheerful, glad", "Pick": "glad"},
            2: {"Word": "calm", "Synonyms": "still, quiet", "Pick": "still"},
        }
        tracker = JobTracker()

        started = _refresher(_settings(_PICK), notes, tracker).refresh_note_type(
            "Vocab"
        )

        assert started is True
        assert anki.queries == ['note:"Vocab"']
        assert len(anki.ops) == 1
        writer = anki.ops[0].__self__
        assert [(c.note_id, c.field) for c in writer._changes] == [(1, "Pick")]
        assert not tracker.active
        assert anki.tooltips  # the learner is told what happened

    def test_a_note_type_with_nothing_derived_does_nothing(self, anki):
        plain = SmartNotesFieldConfig(field="Pick", type="text", enabled=True)

        assert _refresher(_settings(plain), {}).refresh_note_type("Vocab") is False
        assert _refresher(_settings(_PICK), {}).refresh_note_type("Other") is False
        assert anki.ops == [] and anki.queries == []

    def test_waits_for_a_running_batch(self, anki):
        tracker = JobTracker()
        tracker.start(10)

        assert _refresher(_settings(_PICK), {}, tracker).refresh_note_type("Vocab")
        assert anki.retries and anki.queries == []

    def test_after_teardown_it_answers_nothing(self, anki):
        refresher = _refresher(_settings(_PICK), {})
        refresher.teardown()

        assert refresher.refresh_note_type("Vocab") is False
