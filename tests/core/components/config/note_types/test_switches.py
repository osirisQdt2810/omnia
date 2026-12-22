"""A retired per-scope bool setting moved into the scopes' own switches, once (pure)."""

from __future__ import annotations

from omnia.core.components.config.note_types import (
    OVERRIDES_KEY,
    NoteTypeOverrides,
    ScopeSwitchAdoption,
)

_KEY = "answer_by_voice"


def _section(table: dict) -> dict:
    return {"x": 1, OVERRIDES_KEY: table}


def _adopt(table: dict):
    return ScopeSwitchAdoption(_KEY).adopt(_section(table))


class TestNoteTypes:
    def test_false_switches_the_note_type_off_and_the_key_goes(self):
        table = _adopt({"1": {"name": "A", "values": {_KEY: False, "b": 2}}})
        assert table == {"1": {"name": "A", "values": {"b": 2}, "enabled": False}}

    def test_true_leaves_the_note_type_on(self):
        table = _adopt({"1": {"name": "A", "values": {_KEY: True}, "colour": "red"}})
        assert table == {"1": {"name": "A", "values": {}, "colour": "red"}}

    def test_an_existing_bool_switch_wins(self):
        table = _adopt({"1": {"name": "A", "values": {_KEY: False}, "enabled": True}})
        assert table == {"1": {"name": "A", "values": {}, "enabled": True}}


class TestCards:
    def test_a_card_stores_only_what_differs_from_its_note_type(self):
        table = _adopt(
            {
                "1": {
                    "name": "A",
                    "values": {_KEY: False},
                    "cards": {
                        "same": {"values": {_KEY: False}},
                        "on": {"values": {_KEY: True}},
                        "unset": {"values": {"b": 1}},
                    },
                },
                "2": {
                    "name": "B",
                    "values": {_KEY: True},
                    "cards": {
                        "off": {"values": {_KEY: False}},
                        "same": {"values": {_KEY: True}},
                    },
                },
            }
        )
        assert table["1"]["enabled"] is False
        assert table["1"]["cards"] == {
            "same": {"values": {}},
            "on": {"values": {}, "enabled": True},
            "unset": {"values": {"b": 1}},
        }
        assert "enabled" not in table["2"]
        assert table["2"]["cards"] == {
            "off": {"values": {}, "enabled": False},
            "same": {"values": {}},
        }

    def test_a_card_of_a_cards_only_entry_compares_with_on(self):
        table = _adopt({"1": {"name": "A", "cards": {"c": {"values": {_KEY: False}}}}})
        assert table == {
            "1": {"name": "A", "cards": {"c": {"values": {}, "enabled": False}}}
        }

    def test_a_cards_existing_bool_switch_wins(self):
        table = _adopt(
            {
                "1": {
                    "name": "A",
                    "values": {},
                    "cards": {"c": {"values": {_KEY: False}, "enabled": True}},
                }
            }
        )
        assert table["1"]["cards"]["c"] == {"values": {}, "enabled": True}

    def test_an_older_builds_fill_under_a_switched_note_type_is_only_dropped(self):
        # This build switched the note type off; an older build's completion then filled the
        # retired key into both scopes. The card follows its note type and stays off.
        table = _adopt(
            {
                "1": {
                    "name": "A",
                    "values": {_KEY: True},
                    "enabled": False,
                    "cards": {"wordweb": {"values": {_KEY: True}}},
                }
            }
        )
        assert table == {
            "1": {
                "name": "A",
                "values": {},
                "enabled": False,
                "cards": {"wordweb": {"values": {}}},
            }
        }
        assert NoteTypeOverrides(table).enabled(1, "wordweb") is False

    def test_what_resolves_after_is_what_the_key_said(self):
        stored = {
            "1": {
                "name": "A",
                "values": {_KEY: False},
                "cards": {"on": {"values": {_KEY: True}}, "off": {"values": {}}},
            }
        }
        adopted = NoteTypeOverrides(_adopt(stored))
        assert adopted.enabled(1) is False
        assert adopted.enabled(1, "on") is True
        assert adopted.enabled(1, "off") is False


class TestLeftAlone:
    def test_nothing_to_adopt_is_none(self):
        assert _adopt({"1": {"name": "A", "values": {"b": 1}}}) is None
        assert ScopeSwitchAdoption(_KEY).adopt({}) is None

    def test_a_non_bool_value_stays_and_writes_nothing(self):
        assert _adopt({"1": {"name": "A", "values": {_KEY: "no"}}}) is None

    def test_a_second_run_writes_nothing(self):
        table = _adopt(
            {
                "1": {
                    "name": "A",
                    "values": {_KEY: False},
                    "cards": {"c": {"values": {_KEY: True}}},
                }
            }
        )
        assert ScopeSwitchAdoption(_KEY).adopt(_section(table)) is None

    def test_malformed_entries_and_the_section_are_kept(self):
        section = _section({"junk": "x", "1": {"name": "A", "values": {_KEY: False}}})
        table = ScopeSwitchAdoption(_KEY).adopt(section)
        assert table["junk"] == "x"
        assert section[OVERRIDES_KEY]["1"]["values"] == {_KEY: False}


class TestFeatureWide:
    """The key's feature-wide value: ``false`` becomes ``run_unlisted = false``."""

    def test_false_becomes_run_unlisted_off(self):
        assert ScopeSwitchAdoption(_KEY).feature_wide({_KEY: False}) == {
            "run_unlisted": False
        }

    def test_a_stored_run_unlisted_wins(self):
        section = {_KEY: False, "run_unlisted": True}
        assert ScopeSwitchAdoption(_KEY).feature_wide(section) == {}

    def test_a_stored_run_unlisted_that_is_not_a_bool_wins_too(self):
        section = {_KEY: False, "run_unlisted": "yes"}
        assert ScopeSwitchAdoption(_KEY).feature_wide(section) == {}

    def test_true_absent_or_not_a_bool_is_nothing(self):
        for section in ({_KEY: True}, {}, {_KEY: "no"}):
            assert ScopeSwitchAdoption(_KEY).feature_wide(section) is None
