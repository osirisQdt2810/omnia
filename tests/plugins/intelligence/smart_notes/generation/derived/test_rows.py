"""Which rows a refresh of existing notes re-runs: free derived rows and the free voices that follow."""

from __future__ import annotations

from omnia.core.intelligence.providers.presets import AUTO_VOICES
from omnia.plugins.intelligence.smart_notes.config import (
    FieldDep,
    FieldToolConfig,
    SmartNotesFieldConfig,
    SmartNotesNoteTypeConfig,
)
from omnia.plugins.intelligence.smart_notes.generation.derived import DerivedRows

_CLOZE = [FieldToolConfig(tool="cloze", params={"sentence_field": "Sentence"})]


def _row(field, *, tools=_CLOZE, follows=(), type_="text", **extra):
    return SmartNotesFieldConfig(
        field=field,
        type=type_,
        enabled=True,
        tools=list(tools),
        depends_on=[FieldDep(field=name, recompute=True) for name in follows],
        **extra,
    )


def _config(*rows):
    return SmartNotesNoteTypeConfig(
        note_type="Vocab", base_field="Word", fields=list(rows)
    )


def _voice(field, follows, voice="en-US-AriaNeural", provider="edge_tts"):
    return _row(
        field,
        tools=[FieldToolConfig(tool="ai")],
        follows=follows,
        type_="tts",
        provider=provider,
        voice=voice,
    )


class TestTheDerivedRows:
    def test_a_free_row_that_follows_its_source_is_derived(self):
        rows = DerivedRows(_config(_row("Pick", follows=["Sentence"])))

        assert rows.derived == {"pick"}

    def test_a_free_row_that_declares_nothing_is_left_to_the_learner(self):
        # A cloze shaped by hand must not be replaced by what its tool would make.
        assert not DerivedRows(_config(_row("Cloze")))

    def test_a_row_that_needs_an_llm_or_an_unknown_tool_is_never_derived(self):
        rows = DerivedRows(
            _config(
                _row("Quiz", tools=[FieldToolConfig(tool="ai")], follows=["Pick"]),
                _row(
                    "Theirs", tools=[FieldToolConfig(tool="user:nope")], follows=["X"]
                ),
            )
        )

        assert not rows


class TestTheFollowers:
    def test_a_named_voice_following_a_derived_row_follows_it(self):
        rows = DerivedRows(
            _config(_row("Pick", follows=["Sentence"]), _voice("Pick audio", ["Pick"]))
        )

        assert rows.followers == {"pick audio"}

    def test_an_auto_detect_voice_or_an_inherited_one_does_not(self):
        # Detecting the language asks the LLM; an inherited voice may be Auto-detect.
        rows = DerivedRows(
            _config(
                _row("Pick", follows=["Sentence"]),
                _voice("Auto audio", ["Pick"], voice=AUTO_VOICES),
                _voice("Inherited audio", ["Pick"], provider=""),
            )
        )

        assert rows.followers == frozenset()

    def test_an_ai_text_row_never_follows_even_with_the_flag(self):
        rows = DerivedRows(
            _config(
                _row("Pick", follows=["Sentence"]),
                _row("Quiz", tools=[FieldToolConfig(tool="ai")], follows=["Pick"]),
            )
        )

        assert rows.followers == frozenset()


class TestTheRunConfig:
    def test_derived_rows_overwrite_and_followers_keep_their_switch(self):
        config = _config(
            _row("Pick", follows=["Sentence"]),
            _voice("Pick audio", ["Pick"]),
            _row("Audio name", follows=["Pick audio"]),
            _row("Quiz", tools=[FieldToolConfig(tool="ai")]),
        )

        run = DerivedRows(config).run_config()

        assert run is not None
        assert [(row.field, row.overwrite) for row in run.fields] == [
            ("Pick", True),
            ("Pick audio", False),
            ("Audio name", True),
        ]

    def test_nothing_to_run_without_a_derived_row(self):
        assert DerivedRows(_config(_row("Cloze"))).run_config() is None
