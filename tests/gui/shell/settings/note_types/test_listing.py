"""The popover's rows (note types, their cards under them), the badge and what can be added."""

from __future__ import annotations

import types

import omnia.plugins  # noqa: F401 — registers plugins so config_model resolves
from omnia.core.components.config.note_types import OVERRIDES_KEY, NoteTypeOverrides
from omnia.core.registry import get_registered
from omnia.gui.shell.settings.note_types import NoteTypeListing, NoteTypeRow

_STORED = {
    "42": {"name": "Basic (old name)", "values": {"threshold": 0.9, "high_ease": "no"}},
    "99": {"name": "Gone", "values": {"threshold": 0.5}},
    "7": {
        "name": "vocab",
        "values": {"threshold": 0.8},
        "cards": {
            "gone card": {"values": {"threshold": 0.1}},
            "mean2word": {"values": {"threshold": 0.7}},
        },
    },
    "8": {"name": "Pairs", "cards": {"b": {"values": {"threshold": 0.6}}}},
}
_COLLECTION = [
    (42, "Basic", ("Card 1",)),
    (7, "Vocab", ("word2mean", "mean2word")),
    (8, "Pairs", ("a", "b")),
    (5, "Cloze", ("Cloze",)),
    (3, "alpha", ("one", "two")),
]


def _differs(values) -> int:
    """Rows differing from a default threshold of 0.7 (a stand-in for the panel's count)."""
    return int(values.get("threshold", 0.7) != 0.7) + int("high_ease" in values)


def _listing() -> NoteTypeListing:
    return NoteTypeListing(NoteTypeOverrides(_STORED), _COLLECTION, _differs)


class TestRows:
    def test_note_types_by_name_each_with_its_cards_under_it(self):
        assert _listing().rows() == [
            NoteTypeRow("42", "", "Basic", "Basic", False, 2, True),
            NoteTypeRow("99", "", "Gone", "Gone", True, 1, True),
            NoteTypeRow("8", "", "Pairs", "Pairs", False, 0, False),
            NoteTypeRow("8", "b", "Pairs", "Pairs › b", False, 1, True),
            NoteTypeRow("7", "", "Vocab", "Vocab", False, 1, True),
            NoteTypeRow("7", "mean2word", "Vocab", "Vocab › mean2word", False, 0, True),
            NoteTypeRow("7", "gone card", "Vocab", "Vocab › gone card", True, 1, True),
        ]

    def test_differs_counts_against_the_default_not_the_stored_keys(self):
        full = {"7": {"name": "V", "values": {"threshold": 0.7, "pass_ease": "good"}}}
        rows = NoteTypeListing(NoteTypeOverrides(full), _COLLECTION, _differs).rows()
        assert rows[0].differs == 0

    def test_without_a_collection_every_stored_one_is_listed_as_missing(self):
        rows = NoteTypeListing(NoteTypeOverrides(_STORED), []).rows()
        assert {row.name for row in rows} == {
            "Basic (old name)",
            "Gone",
            "vocab",
            "Pairs",
        }
        assert all(row.missing for row in rows)


class TestEnabled:
    def test_each_row_says_whether_the_feature_runs_there_and_a_heading_is_on(self):
        stored = {
            "42": {"name": "Basic", "values": {}, "enabled": False},
            "7": {
                "name": "Vocab",
                "values": {},
                "enabled": False,
                "cards": {
                    "word2mean": {"values": {}, "enabled": True},
                    "mean2word": {"values": {}},
                },
            },
            "8": {"name": "Pairs", "cards": {"b": {"values": {}, "enabled": False}}},
        }
        rows = NoteTypeListing(NoteTypeOverrides(stored), _COLLECTION).rows()

        assert [(row.label, row.stored, row.enabled) for row in rows] == [
            ("Basic", True, False),
            ("Pairs", False, True),  # a heading: its note type has no switch
            ("Pairs › b", True, False),
            ("Vocab", True, False),
            ("Vocab › word2mean", True, True),  # its own switch wins
            ("Vocab › mean2word", True, False),  # it follows its note type
        ]

    def test_templates_of_are_the_collections_in_order(self):
        assert _listing().templates_of("7") == ("word2mean", "mean2word")
        assert _listing().templates_of("1234") == ()


class TestAddable:
    def test_unstored_note_types_and_cards_of_note_types_with_two_templates(self):
        assert _listing().addable() == [
            {"id": "3", "card": "", "label": "alpha"},
            {"id": "3", "card": "one", "label": "alpha › one"},
            {"id": "3", "card": "two", "label": "alpha › two"},
            {"id": "5", "card": "", "label": "Cloze"},
            {"id": "8", "card": "", "label": "Pairs"},
            {"id": "8", "card": "a", "label": "Pairs › a"},
            {"id": "7", "card": "word2mean", "label": "Vocab › word2mean"},
        ]

    def test_the_payload_carries_rows_addable_and_the_stored_count(self):
        payload = _listing().payload()
        assert payload["count"] == 6  # the heading row is not stored
        assert payload["rows"][0] == {
            "id": "42",
            "card": "",
            "name": "Basic",
            "label": "Basic",
            "missing": False,
            "differs": 2,
            "stored": True,
            "enabled": True,
        }

    def test_names_and_labels_prefer_the_live_name(self):
        listing = _listing()
        assert listing.name_of("42") == "Basic"
        assert listing.name_of("99") == "Gone"
        assert listing.name_of("1234") == "1234"
        assert listing.label_of("7", "word2mean") == "Vocab › word2mean"
        assert listing.has_card("7", "word2mean") and not listing.has_card("7", "x")


class TestBadge:
    def test_a_feature_without_flags_has_no_button(self):
        repo = types.SimpleNamespace(raw_section=lambda _id: {})
        word_lookup = get_registered()["word_lookup"]()
        assert NoteTypeListing.badge(word_lookup, repo) == (None, False)

    def test_voice_answer_counts_its_scopes_like_audio_speed(self):
        repo = types.SimpleNamespace(raw_section=lambda _id: {OVERRIDES_KEY: _STORED})
        voice = get_registered()["voice_answer"]()
        speed = get_registered()["audio_speed"]()
        assert NoteTypeListing.badge(voice, repo) == (6, False)
        assert NoteTypeListing.badge(voice, repo) == NoteTypeListing.badge(speed, repo)

    def test_a_flagged_feature_counts_its_stored_scopes(self):
        repo = types.SimpleNamespace(raw_section=lambda _id: {OVERRIDES_KEY: _STORED})
        typed = get_registered()["answer_grading"]()
        assert NoteTypeListing.badge(typed, repo) == (6, False)

    def test_an_own_page_passes_through_without_a_count(self):
        plugin = types.SimpleNamespace(own_note_type_page=True, config_model=None)
        assert NoteTypeListing.badge(plugin, None) == (None, True)
