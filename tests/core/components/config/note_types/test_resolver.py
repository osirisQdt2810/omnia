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
    def __init__(self, note_type_id: int, template: str = "Card 1") -> None:
        self.asked = 0
        self.templates_read = 0
        self._id = note_type_id
        self._template = template

    def note_type(self) -> dict:
        self.asked += 1
        return {"id": self._id}

    def template(self) -> dict:
        self.templates_read += 1
        return {"name": self._template}


def _carded(**cards) -> dict:
    """Note type 42 stores a full copy, with ``cards`` under it."""
    return {
        "name": "Vocab",
        "values": {"delay": 5.0, "mode": "auto"},
        "cards": {name: {"values": values} for name, values in cards.items()},
    }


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


class TestFullCopies:
    def test_a_stored_copy_ignores_a_later_change_of_the_section(self):
        stored = {"42": _carded(word2mean={"delay": 1.0, "mode": "auto"})}
        before = NoteTypeSettings(_Settings, {"delay": 2.0, OVERRIDES_KEY: stored})
        after = NoteTypeSettings(_Settings, {"delay": 8.0, OVERRIDES_KEY: stored})
        assert before.for_note_type(42).delay == after.for_note_type(42).delay == 5.0
        card = _Card(42, "word2mean")
        assert before.for_card(card).delay == after.for_card(card).delay == 1.0
        assert after.for_card(_Card(7)).delay == 8.0


class TestCardScopes:
    def test_card_wins_over_note_type_wins_over_base(self):
        settings = NoteTypeSettings(
            _Settings,
            _section(
                **{"42": _carded(word2mean={"delay": 1.0}), "7": _entry(delay=4.0)}
            ),
        )
        assert settings.for_card(_Card(42, "word2mean")).delay == 1.0
        assert settings.for_card(_Card(42, "mean2word")).delay == 5.0
        assert settings.for_card(_Card(7)).delay == 4.0
        assert settings.for_card(_Card(8)).delay == 2.0

    def test_a_card_missing_a_key_reads_its_note_types(self):
        settings = NoteTypeSettings(
            _Settings,
            _section(
                **{
                    "42": {
                        "name": "V",
                        "values": {"mode": "semi_auto"},
                        "cards": {"a": {"values": {"delay": 1.0}}},
                    }
                }
            ),
        )
        assert settings.own(42, "a") == {"mode": "semi_auto", "delay": 1.0}
        got = settings.for_note_type(42, "a")
        assert (got.delay, got.mode) == (1.0, "semi_auto")

    def test_a_cards_only_entry_leaves_the_note_type_on_the_base(self):
        stored = {"42": {"name": "V", "cards": {"a": {"values": {"delay": 1.0}}}}}
        settings = NoteTypeSettings(_Settings, _section(**stored))
        assert settings.for_note_type(42) is settings.base
        assert settings.for_card(_Card(42, "a")).delay == 1.0

    def test_no_template_is_read_without_card_scopes(self):
        card = _Card(42, "word2mean")
        settings = NoteTypeSettings(_Settings, _section(**{"42": _entry(delay=9.0)}))
        assert settings.for_card(card).delay == 9.0
        assert card.templates_read == 0

    def test_a_template_is_read_only_for_a_note_type_with_card_scopes(self):
        settings = NoteTypeSettings(
            _Settings,
            _section(**{"42": _carded(a={"delay": 1.0}), "7": _entry(delay=4.0)}),
        )
        other = _Card(7)
        carded = _Card(42, "a")
        assert settings.scope_of(other) == (7, "")
        assert settings.scope_of(carded) == (42, "a")
        assert settings.scope_of(_Card(42, "b")) == (42, "")  # no scope of its own
        assert other.templates_read == 0 and carded.templates_read == 1

    def test_nothing_is_read_when_nothing_is_stored(self):
        card = _Card(42)
        settings = NoteTypeSettings(_Settings, {"delay": 2.0})
        assert settings.scope_of(card) == (None, "")
        assert card.asked == 0 and card.templates_read == 0

    def test_an_unreadable_template_reads_the_note_types(self, monkeypatch):
        def broken(_card):
            raise KeyError("name")

        monkeypatch.setattr(anki_compat, "card_template_name", broken)
        settings = NoteTypeSettings(
            _Settings, _section(**{"42": _carded(a={"delay": 1.0})})
        )
        assert settings.scope_of(_Card(42, "a")) == (42, "")
        assert settings.for_card(_Card(42, "a")).delay == 5.0

    def test_each_scope_is_cached_apart(self):
        settings = NoteTypeSettings(
            _Settings, _section(**{"42": _carded(a={"delay": 1.0})})
        )
        card_scope = settings.for_note_type(42, "a")
        assert card_scope is settings.for_note_type("42", "a")
        assert card_scope is not settings.for_note_type(42)

    def test_derived_is_built_once_per_scope(self):
        built = []

        def build(settings: _Settings) -> float:
            built.append(settings.delay)
            return settings.delay

        settings = NoteTypeSettings(
            _Settings, _section(**{"42": _carded(a={"delay": 1.0})})
        )
        for _ in range(2):
            settings.derived(_Card(42, "a"), build)
            settings.derived(_Card(42, "b"), build)
        assert built == [1.0, 5.0]

    def test_scope_key(self):
        assert NoteTypeSettings.scope_key(42) == "42"
        assert NoteTypeSettings.scope_key("42", "a") == "42/a"
        assert NoteTypeSettings.scope_key(None, "a") == ""

    def test_every_lists_each_stored_scope(self):
        settings = NoteTypeSettings(
            _Settings, _section(**{"42": _carded(a={"delay": 1.0})})
        )
        assert [s.delay for s in settings.every()] == [2.0, 5.0, 1.0]


class _Fields(BaseModel):
    delay: float = Field(3.0, per_note_type=True)
    field: str = Field("", per_note_type=True, scoped_only=True)


class TestAScopedOnlyField:
    """A ``scoped_only`` field has no feature-wide value: only a note type's or card's own."""

    def test_its_section_value_is_never_read(self):
        settings = NoteTypeSettings(_Fields, {"delay": 2.0, "field": "Back"})

        assert (settings.base.delay, settings.base.field) == (2.0, "")
        assert NoteTypeSettings.scoped_only_keys(_Fields) == frozenset({"field"})

    def test_a_note_type_reads_its_own(self):
        section = {
            "field": "Back",
            OVERRIDES_KEY: {"42": {"name": "Basic", "values": {"field": "Say"}}},
        }
        settings = NoteTypeSettings(_Fields, section)

        assert settings.for_note_type(42).field == "Say"
        assert settings.for_note_type(7).field == ""

    def test_a_given_base_drops_it_too(self):
        settings = NoteTypeSettings(_Fields, {}, base=_Fields(delay=1.0, field="Back"))

        assert (settings.base.delay, settings.base.field) == (1.0, "")


def _switched_off(**cards) -> dict:
    """Note type 42 stores a full copy and is switched off; ``cards`` map name → switch."""
    return {
        "name": "Vocab",
        "values": {"delay": 5.0, "mode": "auto"},
        "enabled": False,
        "cards": {
            name: {"values": {"delay": 1.0}, **({} if on is None else {"enabled": on})}
            for name, on in cards.items()
        },
    }


class TestScopeSwitch:
    def test_nothing_stored_is_on_without_reading_the_card(self, monkeypatch):
        def untouchable(_card):
            raise AssertionError("anki_compat read")

        monkeypatch.setattr(anki_compat, "card_note_type_id", untouchable)
        monkeypatch.setattr(anki_compat, "card_template_name", untouchable)
        bare = NoteTypeSettings(_Settings, {"delay": 2.0})
        unswitched = NoteTypeSettings(_Settings, _section(**{"42": _carded(a={})}))
        for settings in (bare, unswitched):
            assert settings.enabled_on(object()) is True
            assert settings.enabled_for(42) is True
            assert settings.enabled_for(42, "a") is True

    def test_a_note_type_switched_off_is_off_on_its_cards(self):
        settings = NoteTypeSettings(_Settings, _section(**{"42": _switched_off()}))
        off, other = _Card(42), _Card(7)
        assert settings.enabled_on(off) is False
        assert settings.enabled_on(other) is True
        assert off.templates_read == 0  # no card switch: the template is not read
        assert settings.enabled_for(42) is False and settings.enabled_for(None)

    def test_a_cards_own_switch_wins(self):
        settings = NoteTypeSettings(
            _Settings, _section(**{"42": _switched_off(back=True, front=None)})
        )
        back, front, other = _Card(42, "back"), _Card(42, "front"), _Card(42, "x")
        assert settings.enabled_on(back) is True
        assert settings.enabled_on(front) is False
        assert settings.enabled_on(other) is False
        assert back.templates_read == 1
        assert settings.enabled_for(42, "back") is True

    def test_a_switch_counts_on_a_scope_whose_values_hold_no_known_key(self):
        stored = {"42": {"name": "B", "values": {"future": 1}, "enabled": False}}
        settings = NoteTypeSettings(_Settings, _section(**stored))
        assert settings.for_card(_Card(42)) is settings.base
        assert settings.enabled_on(_Card(42)) is False

    def test_an_unreadable_note_type_is_on(self):
        settings = NoteTypeSettings(_Settings, _section(**{"42": _switched_off()}))
        assert settings.enabled_on(object()) is True

    def test_an_unreadable_template_follows_the_note_type(self, monkeypatch):
        def broken(_card):
            raise KeyError("name")

        monkeypatch.setattr(anki_compat, "card_template_name", broken)
        settings = NoteTypeSettings(
            _Settings, _section(**{"42": _switched_off(back=True)})
        )
        assert settings.enabled_on(_Card(42, "back")) is False


def _unlisted_off(**overrides) -> dict:
    return {**_section(**overrides), "run_unlisted": False}


class TestRunUnlisted:
    """``run_unlisted = false``: a note type the feature stores nothing for is off."""

    def test_an_unlisted_note_type_and_its_cards_are_off(self):
        settings = NoteTypeSettings(_Settings, _unlisted_off())
        assert settings.enabled_on(_Card(7)) is False
        assert settings.enabled_for(7) is False
        assert settings.enabled_for(7, "Card 1") is False
        assert settings.enabled_for(None) is True

    def test_a_listed_note_type_follows_its_own_switch(self):
        stored = {"42": _carded(), "43": {**_switched_off(), "name": "Off"}}
        settings = NoteTypeSettings(_Settings, _unlisted_off(**stored))
        assert settings.enabled_on(_Card(42)) is True
        assert settings.enabled_on(_Card(43)) is False
        assert settings.enabled_on(_Card(7)) is False

    def test_a_card_switch_wins_and_a_card_without_one_follows_its_note_type(self):
        stored = {"42": _switched_off(back=True, front=None)}
        settings = NoteTypeSettings(_Settings, _unlisted_off(**stored))
        assert settings.enabled_on(_Card(42, "back")) is True
        assert settings.enabled_on(_Card(42, "front")) is False
        assert settings.enabled_on(_Card(42, "x")) is False

    def test_a_stored_card_under_an_unlisted_note_type_is_listed(self):
        stored = {"42": {"name": "V", "cards": {"back": {"values": {"delay": 1.0}}}}}
        settings = NoteTypeSettings(_Settings, _unlisted_off(**stored))
        back, front = _Card(42, "back"), _Card(42, "front")
        assert settings.enabled_on(back) is True
        assert settings.enabled_on(front) is False
        assert back.templates_read == 1

    def test_on_or_unreadable_keeps_the_fast_path(self, monkeypatch):
        def untouchable(_card):
            raise AssertionError("anki_compat read")

        monkeypatch.setattr(anki_compat, "card_note_type_id", untouchable)
        for value in (True, "no", None):
            section = {**_section(**{"42": _carded()}), "run_unlisted": value}
            settings = NoteTypeSettings(_Settings, section)
            assert settings.enabled_on(object()) is True
            assert settings.enabled_for(7) is True
