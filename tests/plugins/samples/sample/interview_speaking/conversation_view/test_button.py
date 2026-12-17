"""Tests for ``domain/thread_button``: what the reviewer script gets to draw a card's button."""

from __future__ import annotations

from omnia.core.language import i18n
from omnia.core.reviewer.side import ANSWER, QUESTION
from omnia.plugins.samples.sample.interview_speaking.conversation_view.button import (
    LABELS,
    ThreadButton,
)


class TestPayload:
    def test_carries_the_note_side_corner_and_every_label(self):
        payload = ThreadButton(42, ANSWER, "bottom_right").payload()
        assert (payload["note_id"], payload["side"]) == (42, "answer")
        assert (payload["slot"], payload["corner"]) == (False, "bottom_right")
        assert set(payload["labels"]) == set(LABELS)

    def test_by_default_it_goes_in_the_cards_slot_else_top_left(self):
        payload = ThreadButton(42, QUESTION).payload()
        assert (payload["slot"], payload["corner"]) == (True, "top_left")

    def test_an_unknown_place_or_side_reads_as_the_default(self):
        payload = ThreadButton(1, "elsewhere", "middle").payload()
        assert (payload["side"], payload["slot"], payload["corner"]) == (
            "question",
            True,
            "top_left",
        )

    def test_the_labels_follow_the_interface_language(self):
        i18n.set_language("vi")
        labels = ThreadButton(1, QUESTION).payload()["labels"]
        assert labels["interviewer"] == "Người phỏng vấn:"
        assert labels["show_rest"] == "Xem phần còn lại"
