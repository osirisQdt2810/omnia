"""The full-copy migration: every stored scope is frozen at what it reads today (ADR-098)."""

from __future__ import annotations

from pydantic import BaseModel, Field

from omnia.core.components.config.note_types import (
    OVERRIDES_KEY,
    NoteTypeSettings,
    OverrideCompletion,
)


class _Settings(BaseModel):
    delay: float = Field(3.0, ge=0, per_note_type=True)
    mode: str = Field("auto", per_note_type=True)
    shortcut: str = "Ctrl+J"


class _Unflagged(BaseModel):
    grader_order: dict = {}


def _section(table: dict, **values) -> dict:
    return {"delay": 2.0, **values, OVERRIDES_KEY: table}


class TestComplete:
    def test_a_partial_entry_is_filled_with_what_it_read_before(self):
        section = _section(
            {"42": {"name": "B", "values": {"delay": 9.0}}}, mode="semi_auto"
        )
        before = NoteTypeSettings(_Settings, section).for_note_type(42)
        table = OverrideCompletion(_Settings).complete(section)
        assert table == {
            "42": {"name": "B", "values": {"delay": 9.0, "mode": "semi_auto"}}
        }
        after = NoteTypeSettings(_Settings, {**section, OVERRIDES_KEY: table})
        assert after.for_note_type(42).dict(exclude={OVERRIDES_KEY}) == before.dict(
            exclude={OVERRIDES_KEY}
        )

    def test_a_second_run_writes_nothing(self):
        section = _section({"42": {"name": "B", "values": {"delay": 9.0}}})
        table = OverrideCompletion(_Settings).complete(section)
        assert (
            OverrideCompletion(_Settings).complete({**section, OVERRIDES_KEY: table})
            is None
        )

    def test_a_card_scope_is_filled_over_its_note_type(self):
        section = _section(
            {
                "42": {
                    "name": "V",
                    "values": {"mode": "semi_auto"},
                    "cards": {"a": {"values": {"delay": 1.0}}},
                }
            }
        )
        table = OverrideCompletion(_Settings).complete(section)
        assert table["42"]["values"] == {"mode": "semi_auto", "delay": 2.0}
        assert table["42"]["cards"]["a"]["values"] == {
            "delay": 1.0,
            "mode": "semi_auto",
        }

    def test_unknown_entries_keys_and_values_are_kept(self):
        section = _section(
            {
                "42": {"name": "B", "values": {"future": 1}, "colour": "blue"},
                "x": "junk",
                "7": {"name": "C", "values": [1]},
            }
        )
        table = OverrideCompletion(_Settings).complete(section)
        assert table["42"] == {
            "name": "B",
            "values": {"future": 1, "delay": 2.0, "mode": "auto"},
            "colour": "blue",
        }
        assert table["x"] == "junk" and table["7"] == {"name": "C", "values": [1]}

    def test_a_scope_that_does_not_parse_is_frozen_at_the_base(self):
        section = _section({"42": {"name": "B", "values": {"delay": -5}}})
        table = OverrideCompletion(_Settings, "flip").complete(section)
        assert table["42"]["values"] == {"delay": -5, "mode": "auto"}

    def test_nothing_to_do(self):
        full = {"42": {"name": "B", "values": {"delay": 1.0, "mode": "auto"}}}
        assert OverrideCompletion(_Settings).complete(_section(full)) is None
        assert OverrideCompletion(_Settings).complete({"delay": 1.0}) is None
        assert OverrideCompletion(_Settings).complete(_section({"x": "junk"})) is None

    def test_a_model_that_flags_nothing_is_skipped(self):
        section = {OVERRIDES_KEY: {"42": {"name": "B", "values": {"grader_order": {}}}}}
        assert OverrideCompletion(_Unflagged).complete(section) is None

    def test_answer_gradings_cutoffs_are_frozen_as_read(self):
        from omnia.plugins.grading.answer_grading.config import AnswerGradingSettings

        # A Hard mark above the Good mark reads as the Good mark (the model's validator).
        section = {
            "choice_good_from": 0.6,
            OVERRIDES_KEY: {"42": {"name": "B", "values": {"choice_hard_from": 0.9}}},
        }
        read = NoteTypeSettings(AnswerGradingSettings, section).for_note_type(42)
        table = OverrideCompletion(AnswerGradingSettings).complete(section)
        values = table["42"]["values"]
        assert values["choice_hard_from"] == 0.9  # a stored value is never changed
        assert values["choice_good_from"] == 0.6
        assert values["high_threshold"] == read.high_threshold
        keys = NoteTypeSettings.overridable_keys(AnswerGradingSettings)
        assert keys <= values.keys()
        again = {**section, OVERRIDES_KEY: table}
        now = NoteTypeSettings(AnswerGradingSettings, again).for_note_type(42)
        assert {k: getattr(now, k) for k in keys} == {k: getattr(read, k) for k in keys}
        assert (
            now.choice_hard_from == 0.6
        )  # the validator still reads it as the Good mark

    def test_legacy_grades_keep_their_grading_once_completed(self):
        from omnia.plugins.grading.answer_grading.config import AnswerGradingSettings

        # A section pass of Easy (Easy from the pass mark) under a scope storing only a top
        # band of Good: filling the scope alone would close its Easy band.
        section = {
            "pass_ease": "easy",
            "threshold": 0.7,
            OVERRIDES_KEY: {
                "42": {
                    "name": "B",
                    "values": {"high_ease": "good"},
                    "cards": {"a": {"values": {"fail_ease": "again"}}},
                },
                "7": {"name": "C", "values": {"threshold": 0.8}},
            },
        }
        before = NoteTypeSettings(AnswerGradingSettings, section)
        table = OverrideCompletion(AnswerGradingSettings).complete(section)
        after = NoteTypeSettings(
            AnswerGradingSettings, {**section, OVERRIDES_KEY: table}
        )

        def grading(settings) -> dict:
            return {k: getattr(settings, k) for k in AnswerGradingSettings.__fields__}

        for scope in (("42", ""), ("42", "a"), ("7", "")):
            assert grading(after.for_note_type(*scope)) == grading(
                before.for_note_type(*scope)
            )
        assert after.for_note_type(42).high_threshold == 0.7  # Easy from the pass mark
        assert (
            table["7"]["values"]["threshold"] == 0.8
        )  # a plain value is never changed
        again = {**section, OVERRIDES_KEY: table}
        assert OverrideCompletion(AnswerGradingSettings).complete(again) is None


class TestTheSwitchIsKept:
    def test_completing_a_switched_off_scope_keeps_its_switch(self):
        section = _section(
            {
                "42": {
                    "name": "B",
                    "values": {"delay": 9.0},
                    "enabled": False,
                    "cards": {"c": {"values": {"mode": "auto"}, "enabled": True}},
                }
            }
        )
        table = OverrideCompletion(_Settings).complete(section)
        assert table["42"]["enabled"] is False
        assert table["42"]["values"] == {"delay": 9.0, "mode": "auto"}
        assert table["42"]["cards"]["c"]["enabled"] is True
        assert set(table["42"]["cards"]["c"]["values"]) == {"delay", "mode"}
