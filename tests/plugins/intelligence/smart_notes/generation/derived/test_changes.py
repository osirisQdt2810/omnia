"""One note's refreshed fields: only a value a reader would see change becomes a change."""

from __future__ import annotations

from types import SimpleNamespace

from omnia.plugins.intelligence.smart_notes.engine.generators import GenerationResult
from omnia.plugins.intelligence.smart_notes.generation.derived import (
    DerivedPass,
    FieldChange,
)
from omnia.plugins.intelligence.smart_notes.generation.records.provenance import (
    stamp,
    unstamp,
)


class _Service:
    """Hands back the results it was given and records how it was asked."""

    def __init__(self, results):
        self._results = results
        self.calls = []

    def generate_note(self, config, fields, **kwargs):
        self.calls.append((config, fields, kwargs))
        return self._results, [], []


def _rule(field):
    return SimpleNamespace(target_field=field)


def _text(field, text):
    return (_rule(field), GenerationResult("text", text=text))


def _materialize(rule, result):
    return result.text if result.kind == "text" else f"[sound:{rule.target_field}.mp3]"


class TestOnlyChangesAreKept:
    def test_a_value_that_changed_is_a_change_stored_with_omnias_mark(self):
        service = _Service([_text("Pick", "cheerful")])

        changes = DerivedPass(service, "config").changes_for(
            7, {"Pick": "glad"}, _materialize
        )

        assert len(changes) == 1
        change = changes[0]
        assert (change.note_id, change.field, change.before) == (7, "Pick", "glad")
        assert unstamp(change.value) == "cheerful"
        assert change.value == stamp("cheerful")

    def test_the_same_value_is_not_a_change_mark_or_no_mark(self):
        service = _Service([_text("Pick", "glad"), _text("Name", "glad.mp3")])

        changes = DerivedPass(service, "config").changes_for(
            7, {"Pick": stamp("glad"), "Name": "glad.mp3 "}, _materialize
        )

        assert changes == []

    def test_a_media_result_is_compared_as_the_reference_the_note_holds(self):
        result = (_rule("Pick audio"), GenerationResult("tts", data=b"x", ext="mp3"))
        service = _Service([result])

        changes = DerivedPass(service, "config").changes_for(
            7, {"Pick audio": "[sound:old.mp3]"}, _materialize
        )

        assert changes == [
            FieldChange(7, "Pick audio", "[sound:old.mp3]", "[sound:Pick audio.mp3]")
        ]

    def test_a_field_the_note_does_not_have_is_skipped(self):
        service = _Service([_text("Gone", "x")])

        assert DerivedPass(service, "config").changes_for(7, {}, _materialize) == []


class TestTheRun:
    def test_runs_the_refresh_config_under_the_learners_scope(self):
        service = _Service([])

        DerivedPass(service, "the config", overwrite_scope="ours_only").changes_for(
            7, {"Word": "glad"}, _materialize
        )

        config, fields, kwargs = service.calls[0]
        assert config == "the config"
        assert fields == {"Word": "glad"}
        assert kwargs["overwrite_scope"] == "ours_only"
        assert kwargs["note_id"] == 7
        assert (
            "force_overwrite" not in kwargs
        )  # the derived rows carry their own switch
