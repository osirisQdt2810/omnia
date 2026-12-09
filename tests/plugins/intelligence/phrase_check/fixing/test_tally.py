"""A run's summary: three counts, the way back, a stop and the first failure."""

from __future__ import annotations

from omnia.core.language import i18n
from omnia.plugins.intelligence.phrase_check.fixing import FieldFix, FixTally


class TestCounting:
    def test_each_status_is_counted_and_the_first_failure_kept(self):
        tally = FixTally()
        for fix in (
            FieldFix(FieldFix.CHANGED, value="x"),
            FieldFix(FieldFix.SKIPPED, reason="r"),
            FieldFix(FieldFix.FAILED, reason="first"),
            FieldFix(FieldFix.FAILED, reason="second"),
        ):
            tally = tally.counted(fix)

        assert (tally.changed, tally.skipped, tally.failed) == (1, 1, 2)
        assert tally.first_failure == "first"

    def test_a_stale_change_becomes_a_skip(self):
        tally = FixTally(changed=3).written(written=2, stale=1)

        assert (tally.changed, tally.skipped) == (2, 1)


class TestTheMessage:
    def test_it_names_the_counts_and_the_undo(self):
        message = FixTally(changed=2, skipped=1).message("Ctrl+Z")

        assert "2 changed, 1 skipped, 0 failed" in message
        assert "Ctrl+Z undoes it" in message

    def test_no_change_promises_no_undo(self):
        assert "undo" not in FixTally(skipped=1).message("Ctrl+Z").lower()

    def test_a_stop_and_a_failure_are_said(self):
        message = FixTally(failed=1, first_failure="no key", stopped=True).message("Z")

        assert "Stopped" in message and "no key" in message

    def test_it_reads_in_vietnamese(self):
        i18n.set_language("vi")
        try:
            assert "đã sửa" in i18n.tr(FixTally(changed=1).message("Ctrl+Z"))
        finally:
            i18n.set_language("en")
