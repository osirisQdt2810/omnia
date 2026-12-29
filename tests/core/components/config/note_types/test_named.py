"""The several settings one scope keeps under names of its own (pure)."""

from __future__ import annotations

import pytest

from omnia.core.components.config.note_types import (
    NamedSettingsList,
    NameTakenError,
    NoteTypeOverrides,
    Scope,
)

_STORED = {
    "1": {
        "name": "One",
        "enabled": False,
        "values": {"mode": "auto", "later": 9},
        "cards": {"front": {"values": {"mode": "manual"}}},
    },
    "2": {"name": "Two", "values": {}},
}


_ONE = Scope("1")


def _named(stored=None, scope=_ONE) -> NamedSettingsList:
    return NamedSettingsList(NoteTypeOverrides(stored or _STORED), scope)


def _shown(stored, scope=_ONE) -> list:
    return [(i.name, dict(i.values), i.in_use) for i in _named(stored, scope).all()]


def _edited(stored, values) -> dict:
    """``stored`` once the settings in use were changed on the form."""
    overrides = NoteTypeOverrides(stored)
    return overrides.with_entry("1", "One", values, known=frozenset({"mode", "later"}))


class TestNamedSettings:
    def test_a_scope_without_a_list_has_one_unnamed_copy(self):
        assert _shown(_STORED) == [("Settings 1", {"mode": "auto", "later": 9}, True)]

    def test_adding_copies_the_one_in_use_and_uses_it(self):
        stored = _named().add("  Say it   on the back ")

        assert _shown(stored) == [
            ("Settings 1", {"mode": "auto", "later": 9}, False),
            ("Say it on the back", {"mode": "auto", "later": 9}, True),
        ]

    def test_a_change_belongs_to_the_one_in_use_only(self):
        stored = _edited(_named().add("Back"), {"mode": "manual"})
        back_to_first = _named(stored).use("settings 1")

        assert back_to_first["1"]["values"] == {"mode": "auto", "later": 9}
        assert _shown(back_to_first) == [
            ("Settings 1", {"mode": "auto", "later": 9}, True),
            ("Back", {"mode": "manual"}, False),
        ]
        assert _named(back_to_first).use("Back")["1"]["values"] == {"mode": "manual"}

    def test_everything_else_stored_is_kept(self):
        stored = _named().add("Back")

        assert stored["2"] == _STORED["2"]
        assert stored["1"]["enabled"] is False
        assert stored["1"]["cards"] == _STORED["1"]["cards"]

    def test_a_card_has_a_list_of_its_own(self):
        stored = _named(scope=Scope("1", "front")).add("Typed")

        assert len(_shown(stored, Scope("1", "front"))) == 2
        assert len(_shown(stored)) == 1

    def test_names_are_unique_whatever_their_case(self):
        stored = _named().add("Back")
        with pytest.raises(NameTakenError):
            _named(stored).add("BACK")
        with pytest.raises(NameTakenError):
            _named(stored).rename("Settings 1", "back")

    def test_a_rename_keeps_the_place_and_the_one_in_use(self):
        stored = _named().add("Back")
        renamed = _named(stored).rename("Back", "back")  # its own name, another case

        assert [(n, on) for n, _v, on in _shown(renamed)] == [
            ("Settings 1", False),
            ("back", True),
        ]
        first = _named(renamed).rename("Settings 1", "Front")
        assert [n for n, _v, _on in _shown(first)] == ["Front", "back"]

    def test_the_one_in_use_is_not_removed(self):
        stored = _named().add("Back")
        with pytest.raises(ValueError):
            _named(stored).remove("Back")
        assert [n for n, _v, _on in _shown(_named(stored).remove("Settings 1"))] == [
            "Back"
        ]

    @pytest.mark.parametrize("name", ["", "   ", "x" * 201])
    def test_a_name_is_neither_empty_nor_too_long(self, name):
        with pytest.raises(ValueError):
            _named().add(name)

    def test_a_scope_not_stored_has_nothing_to_name(self):
        with pytest.raises(ValueError):
            _named(scope=Scope("7"))

    def test_unreadable_entries_are_not_shown(self):
        stored = {
            "1": {
                "values": {"mode": "auto"},
                "in_use": 5,
                "saved": [
                    "x",
                    {"name": "", "values": {}},
                    {"name": "B"},
                    {"name": "C", "values": {}},
                ],
            }
        }
        assert _shown(stored) == [
            ("Settings 1", {"mode": "auto"}, True),
            ("C", {}, False),
        ]
