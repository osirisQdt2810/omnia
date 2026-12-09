"""The popover's rows, the badge and the note types to add."""

from __future__ import annotations

import types

import omnia.plugins  # noqa: F401 — registers plugins so config_model resolves
from omnia.core.components.config.note_types import OVERRIDES_KEY, NoteTypeOverrides
from omnia.core.registry import get_registered
from omnia.gui.shell.settings.note_types import NoteTypeListing, NoteTypeRow

_STORED = {
    "42": {"name": "Basic (old name)", "values": {"threshold": 0.9, "high_ease": "no"}},
    "99": {"name": "Gone", "values": {"threshold": 0.5}},
    "7": {"name": "vocab", "values": {"threshold": 0.8}},
}
_COLLECTION = [(42, "Basic"), (7, "Vocab"), (5, "Cloze"), (3, "alpha")]


def _listing() -> NoteTypeListing:
    return NoteTypeListing(NoteTypeOverrides(_STORED), _COLLECTION)


class TestRows:
    def test_live_names_win_and_a_missing_one_keeps_its_stored_name(self):
        assert _listing().rows() == [
            NoteTypeRow(id="42", name="Basic", missing=False, differs=2),
            NoteTypeRow(id="99", name="Gone", missing=True, differs=1),
            NoteTypeRow(id="7", name="Vocab", missing=False, differs=1),
        ]

    def test_without_a_collection_every_stored_one_is_listed_as_missing(self):
        rows = NoteTypeListing(NoteTypeOverrides(_STORED), []).rows()
        assert {row.name for row in rows} == {"Basic (old name)", "Gone", "vocab"}
        assert all(row.missing for row in rows)


class TestAddable:
    def test_the_collections_others_by_name(self):
        assert _listing().addable() == [
            {"id": "3", "name": "alpha"},
            {"id": "5", "name": "Cloze"},
        ]

    def test_the_payload_carries_rows_addable_and_count(self):
        payload = _listing().payload()
        assert payload["count"] == 3
        assert payload["rows"][0] == {
            "id": "42",
            "name": "Basic",
            "missing": False,
            "differs": 2,
        }

    def test_name_of_prefers_the_live_name(self):
        listing = _listing()
        assert listing.name_of("42") == "Basic"
        assert listing.name_of("99") == "Gone"
        assert listing.name_of("1234") == "1234"


class TestBadge:
    def test_a_feature_without_flags_has_no_button(self):
        repo = types.SimpleNamespace(raw_section=lambda _id: {})
        word_lookup = get_registered()["word_lookup"]()
        assert NoteTypeListing.badge(word_lookup, repo) == (None, False)

    def test_a_flagged_feature_counts_its_note_types(self):
        repo = types.SimpleNamespace(raw_section=lambda _id: {OVERRIDES_KEY: _STORED})
        typed = get_registered()["typed_accuracy"]()
        assert NoteTypeListing.badge(typed, repo) == (3, False)

    def test_an_own_page_passes_through_without_a_count(self):
        plugin = types.SimpleNamespace(own_note_type_page=True, config_model=None)
        assert NoteTypeListing.badge(plugin, None) == (None, True)
