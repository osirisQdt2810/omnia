"""Note Maintenance's run messages follow Omnia's interface language."""

from __future__ import annotations

from omnia.core.language import i18n
from omnia.gui.shell.settings.form.choices.field import FieldChoices
from omnia.plugins.editing.note_maintenance.collection.apply import ApplyOutcome
from omnia.plugins.editing.note_maintenance.planning.runner import (
    ChangePlan,
    SkippedNotes,
    SkipReason,
)


class TestInVietnamese:
    def setup_method(self):
        i18n.set_language("vi")

    def test_the_outcome_keeps_its_counts_and_its_shortcut(self):
        message = ApplyOutcome(written_note_count=3, stale_note_ids=(1, 2)).message
        assert message.startswith("Omnia: đã cập nhật 3 note — Ctrl+Z")
        assert "2 note đã thay đổi" in message

    def test_the_skip_summary_is_one_vietnamese_sentence(self):
        plan = ChangePlan(
            (), (SkippedNotes("Basic", SkipReason.DISABLED, note_count=2),)
        )
        assert (
            plan.skip_summary
            == "Đã bỏ qua 2 note thuộc 'Basic' — note type này đang tắt."
        )

    def test_a_stale_field_is_marked_in_vietnamese(self):
        [stale] = [e for e in FieldChoices(["Front"]).entries("Old") if e.is_stale]
        assert stale.value == "Old"
        assert stale.label == "Old — không có trong note type này"
