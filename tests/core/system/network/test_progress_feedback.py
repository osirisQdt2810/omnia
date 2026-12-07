"""Tests for the progress-dialog side of a pinned download, where there is no Anki."""

from __future__ import annotations

from omnia.core.system.network.progress_feedback import AnkiProgressFeedback


class TestAnkiProgressFeedback:
    """The bridge to Anki's dialog, exercised where there is no Anki (conftest sets mw None)."""

    def test_no_dialog_means_never_cancelled_rather_than_an_error(self):
        """A missing dialog must read as "nobody cancelled", not as a cancel and not as a crash.

        Getting this backwards would abort every download on a path that has no dialog — the
        review-time one — with a message blaming the user for a click they never made.
        """
        assert AnkiProgressFeedback().cancelled() is False

    def test_reporting_without_a_dialog_is_silent(self):
        AnkiProgressFeedback().report("voice.onnx: 4.2/63.2 MB (6%)")  # must not raise
