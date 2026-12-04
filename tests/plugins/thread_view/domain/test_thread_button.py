"""Tests for ``domain/thread_button``: what the reviewer script gets to draw a card's button."""

from __future__ import annotations

from omnia.core import i18n
from omnia.core.reviewer.side import ANSWER, QUESTION
from omnia.plugins.thread_view.domain import LABELS, ThreadButton


class TestPayload:
    def test_carries_the_note_side_corner_and_every_label(self):
        payload = ThreadButton(42, ANSWER, "bottom_right").payload()
        assert (payload["note_id"], payload["side"], payload["position"]) == (
            42,
            "answer",
            "bottom_right",
        )
        assert set(payload["labels"]) == set(LABELS)

    def test_an_unknown_corner_or_side_reads_as_the_default(self):
        payload = ThreadButton(1, "elsewhere", "middle").payload()
        assert (payload["side"], payload["position"]) == ("question", "top_left")

    def test_the_labels_follow_the_interface_language(self):
        i18n.set_language("vi")
        labels = ThreadButton(1, QUESTION).payload()["labels"]
        assert labels["interviewer"] == "Người phỏng vấn:"
        assert labels["show_rest"] == "Xem phần còn lại"
