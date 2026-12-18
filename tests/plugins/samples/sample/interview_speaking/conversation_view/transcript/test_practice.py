"""One practised step: key phrases said and missed, and a slow start."""

from __future__ import annotations

from omnia.core.language import i18n
from omnia.plugins.samples.sample.interview_speaking.conversation_view.transcript import (
    SLOW_START_MS,
    PracticeTurn,
)


class TestPracticeTurn:
    def test_from_a_key_phrase_check(self):
        turn = PracticeTurn.checked(
            [{"phrase": "a", "covered": True}, {"phrase": "b", "covered": False}, {}],
            1200,
        )
        assert (turn.covered, turn.missed, turn.slow) == (("a",), ("b",), False)
        assert turn.payload()["said"] == "1 of 2 key phrases"

    def test_from_the_learners_ticks(self):
        turn = PracticeTurn.ticked(["a", "b", "c"], ["c", "x"], -5)
        assert (turn.covered, turn.missed, turn.start_ms) == (("c",), ("a", "b"), 0)

    def test_a_late_start_is_slow(self):
        turn = PracticeTurn(start_ms=SLOW_START_MS + 2400)
        payload = turn.payload()
        assert turn.slow and payload["slowWords"] == "slow start: 7 s"
        assert payload["said"] == "No key phrases to check."

    def test_in_vietnamese(self):
        i18n.set_language("vi")
        assert PracticeTurn(("a",), ("b",)).payload()["said"] == "1/2 cụm từ khóa"
