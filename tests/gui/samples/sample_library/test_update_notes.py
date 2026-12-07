"""What an update brings, said before Update: the pane's block, the dialog's lines, the row's line."""

from __future__ import annotations

from omnia.core.language import i18n
from omnia.gui.samples.sample_library.update_notes import (
    FULL_SYNC,
    REASSURANCE,
    UpdateNotes,
)
from omnia.plugins.samples.sample_library.catalog import ChangeLog


def _changes(*versions: str):
    return ChangeLog.from_value(
        [
            {
                "version": v,
                "en": [f"First in {v}.", f"Second in {v}."],
                "vi": [f"Đầu {v}.", f"Hai {v}."],
            }
            for v in versions
        ]
    ).entries


class TestThePanesBlock:
    def test_each_newer_version_with_its_bullets_then_what_is_kept(self):
        payload = UpdateNotes(_changes("1.1.2", "1.1.1")).payload()

        assert payload["title"] == "What's new"
        assert payload["entries"] == [
            {
                "version": "Version 1.1.2",
                "notes": ["First in 1.1.2.", "Second in 1.1.2."],
            },
            {
                "version": "Version 1.1.1",
                "notes": ["First in 1.1.1.", "Second in 1.1.1."],
            },
        ]
        assert payload["more"] == ""
        assert payload["reassure"] == [str(REASSURANCE)]

    def test_the_reassurance_says_what_stays_and_how_to_undo(self):
        assert "card templates and styling" in REASSURANCE
        assert (
            "review history" in REASSURANCE
            and "Undo in Anki's Edit menu" in REASSURANCE
        )

    def test_a_field_or_card_type_added_says_the_full_sync(self):
        payload = UpdateNotes(_changes("1.2.0"), adds_structure=True).payload()

        assert payload["reassure"] == [str(REASSURANCE), str(FULL_SYNC)]

    def test_it_stays_compact_older_versions_are_counted(self):
        payload = UpdateNotes(_changes("1.4", "1.3", "1.2", "1.1", "1.0")).payload()

        assert [e["version"] for e in payload["entries"]] == [
            "Version 1.4",
            "Version 1.3",
            "Version 1.2",
        ]
        assert payload["more"] == "…and 2 earlier update(s)."

    def test_it_speaks_vietnamese(self):
        i18n.set_language("vi")

        payload = UpdateNotes(_changes("1.1.2"), adds_structure=True).payload()

        assert payload["title"] == "Có gì mới"
        assert payload["entries"][0] == {
            "version": "Phiên bản 1.1.2",
            "notes": ["Đầu 1.1.2.", "Hai 1.1.2."],
        }
        assert payload["reassure"] == [REASSURANCE.vi, FULL_SYNC.vi]


class TestTheRowsLine:
    def test_the_newest_changes_first_bullet(self):
        assert UpdateNotes(_changes("1.1.2", "1.1.1")).headline == (
            "New in 1.1.2: First in 1.1.2."
        )

    def test_in_vietnamese(self):
        i18n.set_language("vi")

        assert UpdateNotes(_changes("1.1.2")).headline == "Mới ở 1.1.2: Đầu 1.1.2."

    def test_none_without_changes(self):
        assert UpdateNotes(()).headline == ""


class TestTheDialogsLines:
    def test_every_change_then_what_is_kept(self):
        lines = UpdateNotes(_changes("1.1.2", "1.1.1"), adds_structure=True).lines()

        assert lines == [
            "What's new:",
            "1.1.2",
            "• First in 1.1.2.",
            "• Second in 1.1.2.",
            "1.1.1",
            "• First in 1.1.1.",
            "• Second in 1.1.1.",
            str(REASSURANCE),
        ]

    def test_without_changes_only_what_is_kept(self):
        assert UpdateNotes(()).lines() == [str(REASSURANCE)]
