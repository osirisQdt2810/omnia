"""A feature's settings as they read on each note type: the section with its own values."""

from __future__ import annotations

import types

import pytest
from pydantic import BaseModel, Field, validator

from omnia.core.components.config.note_types import OVERRIDES_KEY, NoteTypeSettings
from omnia.core.system import anki_compat


class _Settings(BaseModel):
    delay: float = Field(3.0, ge=0, per_note_type=True)
    mode: str = Field("auto", per_note_type=True)
    shortcut: str = "Ctrl+J"

    @validator("mode")
    @classmethod
    def _known_mode(cls, value: str) -> str:
        if value not in ("auto", "semi_auto"):
            raise ValueError("unknown mode")
        return value


def _section(**overrides) -> dict:
    return {"delay": 2.0, OVERRIDES_KEY: overrides}


def _entry(**values) -> dict:
    return {"name": "Basic", "values": values}


class _Card:
    def __init__(self, note_type_id: int) -> None:
        self.asked = 0
        self._id = note_type_id

    def note_type(self) -> dict:
        self.asked += 1
        return {"id": self._id}


class TestForNoteType:
    def test_the_note_types_values_go_on_the_section(self):
        settings = NoteTypeSettings(_Settings, _section(**{"42": _entry(delay=9.0)}))
        assert settings.for_note_type(42).delay == 9.0
        assert settings.for_note_type("42").mode == "auto"
        assert settings.base.delay == 2.0

    def test_a_note_type_without_values_reads_the_base(self):
        settings = NoteTypeSettings(_Settings, _section(**{"42": _entry(delay=9.0)}))
        assert settings.for_note_type(7) is settings.base
        assert settings.for_note_type(None) is settings.base

    def test_each_note_type_is_parsed_once(self):
        settings = NoteTypeSettings(_Settings, _section(**{"42": _entry(delay=9.0)}))
        assert settings.for_note_type(42) is settings.for_note_type("42")

    def test_only_the_overridable_keys_apply(self):
        settings = NoteTypeSettings(
            _Settings, _section(**{"42": _entry(shortcut="X", delay=1.0)})
        )
        assert settings.for_note_type(42).shortcut == "Ctrl+J"
        assert settings.own(42) == {"delay": 1.0}

    def test_an_override_that_does_not_parse_reads_the_base_and_says_so_once(
        self, caplog
    ):
        settings = NoteTypeSettings(
            _Settings, _section(**{"42": _entry(mode="sideways")}), plugin_id="flip"
        )
        with caplog.at_level("WARNING"):
            first = settings.for_note_type(42)
            second = settings.for_note_type(42)
        assert first is settings.base and second is settings.base
        said = [r for r in caplog.records if "do not parse" in r.getMessage()]
        assert len(said) == 1 and "flip" in said[0].getMessage()

    def test_a_given_base_is_kept(self):
        base = _Settings(delay=4.0)
        settings = NoteTypeSettings(_Settings, {}, base=base)
        assert settings.base is base

    def test_an_unparseable_section_falls_back_to_the_defaults(self):
        settings = NoteTypeSettings(_Settings, {"delay": "soon"})
        assert settings.base == _Settings()


class TestForCard:
    def test_with_no_overrides_the_card_is_never_read(self):
        card = _Card(42)
        settings = NoteTypeSettings(_Settings, {"delay": 2.0})
        assert settings.for_card(card) is settings.base
        assert card.asked == 0

    def test_the_cards_note_type_decides(self):
        settings = NoteTypeSettings(_Settings, _section(**{"42": _entry(delay=9.0)}))
        assert settings.for_card(_Card(42)).delay == 9.0
        assert settings.for_card(_Card(7)) is settings.base

    def test_a_card_whose_note_type_cannot_be_read_reads_the_base(self):
        settings = NoteTypeSettings(_Settings, _section(**{"42": _entry(delay=9.0)}))
        assert settings.for_card(object()) is settings.base

    def test_the_note_type_is_read_through_anki_compat(self, monkeypatch):
        monkeypatch.setattr(anki_compat, "card_note_type_id", lambda _card: 42)
        settings = NoteTypeSettings(_Settings, _section(**{"42": _entry(delay=9.0)}))
        assert settings.for_card(object()).delay == 9.0


class TestDerived:
    def test_it_is_built_once_per_note_type(self):
        built = []

        def build(settings: _Settings) -> float:
            built.append(settings.delay)
            return settings.delay * 1000

        settings = NoteTypeSettings(_Settings, _section(**{"42": _entry(delay=9.0)}))
        assert settings.derived(_Card(42), build) == 9000
        assert settings.derived(_Card(42), build) == 9000
        assert settings.derived(_Card(7), build) == 2000
        assert settings.derived(_Card(8), build) == 2000
        assert built == [9.0, 2.0]


class TestEvery:
    def test_the_base_then_each_overridden_note_type(self):
        settings = NoteTypeSettings(
            _Settings,
            _section(
                **{
                    "42": _entry(delay=9.0),
                    "7": _entry(mode="semi_auto"),
                    "8": _entry(),
                }
            ),
        )
        assert [(s.delay, s.mode) for s in settings.every()] == [
            (2.0, "auto"),
            (9.0, "auto"),
            (2.0, "semi_auto"),
        ]


class TestOf:
    def test_it_reads_the_raw_section_and_the_enabled_settings(self):
        section = _section(**{"42": _entry(delay=9.0)})
        base = _Settings(delay=2.0)
        ctx = types.SimpleNamespace(
            plugin_id="flip",
            settings=base,
            config=types.SimpleNamespace(raw_section=lambda pid: section),
        )
        settings = NoteTypeSettings.of(ctx, _Settings)
        assert settings.base is base
        assert settings.for_note_type(42).delay == 9.0

    @pytest.mark.parametrize(
        "ctx",
        [
            types.SimpleNamespace(settings=_Settings(delay=5.0)),
            types.SimpleNamespace(
                plugin_id="flip", settings=_Settings(delay=5.0), config=object()
            ),
        ],
    )
    def test_a_fake_context_without_a_config_reads_the_enabled_settings(self, ctx):
        settings = NoteTypeSettings.of(ctx, _Settings)
        assert settings.base.delay == 5.0
        assert settings.for_card(_Card(42)) is settings.base

    def test_overridable_keys_are_the_flagged_fields(self):
        assert NoteTypeSettings.overridable_keys(_Settings) == {"delay", "mode"}
