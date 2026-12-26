"""Teacher's Note's settings: which model reads a card, and where none does."""

from __future__ import annotations

import pytest

from omnia.plugins.samples.sample import TeacherNoteFeature
from omnia.plugins.samples.sample.shared_features.teacher_note.config import (
    ModelChoice,
    TeacherNoteNoteType,
    TeacherNoteSettings,
)


def _entry(**values) -> TeacherNoteNoteType:
    return TeacherNoteNoteType(enabled=True, provider="p", model="m", **values)


class TestWhichModel:
    def test_a_note_type_starts_off_and_then_asks_omnias_default(self):
        assert TeacherNoteNoteType().choice_for("Ask 1") is None
        assert TeacherNoteNoteType(enabled=True).choice_for("Ask 1") == ("", "", "")

    def test_a_card_has_its_own_and_the_others_the_note_types(self):
        entry = _entry(cards={"Talk 2": {"provider": "q", "model": "big"}})

        assert entry.choice_for("Talk 2") == ModelChoice("q", "big", "")
        assert entry.choice_for("Ask 1") == ModelChoice("p", "m", "")

    def test_a_card_may_have_none(self):
        assert _entry(cards={"Talk 1": {"enabled": False}}).choice_for("Talk 1") is None

    @pytest.mark.parametrize("stored", ["big", 3, {"enabled": [1]}, None])
    def test_a_card_that_cannot_be_read_uses_the_note_types(self, stored):
        assert _entry(cards={"Ask 1": stored}).choice_for("Ask 1").model == "m"


class TestTheFeature:
    def test_it_reads_them(self):
        assert TeacherNoteFeature.id == "teacher_note"
        assert TeacherNoteFeature.config_model is TeacherNoteSettings
        assert TeacherNoteFeature.note_type_model is TeacherNoteNoteType

    def test_an_entry_that_is_no_table_does_not_fail_the_section(self):
        assert TeacherNoteSettings(note_types={"A": "x"}).note_types == {"A": "x"}
