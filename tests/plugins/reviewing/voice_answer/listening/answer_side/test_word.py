"""Whether a take said "done": the exact word, case-folded, punctuation dropped."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.voice_answer.listening.answer_side import DoneWord


class TestTheWord:
    @pytest.mark.parametrize(
        "heard", ["done", "Done.", "um done", "okay done", "DONE!", "done, done"]
    )
    def test_done_said_alone_or_among_words_moves_on(self, heard):
        assert DoneWord.heard_in(heard)

    @pytest.mark.parametrize(
        "heard", ["don", "dawn", "down", "undone", "doing", "", "finished"]
    )
    def test_anything_else_is_a_miss(self, heard):
        assert not DoneWord.heard_in(heard)

    def test_next_is_its_own_word(self):
        assert DoneWord.heard_in("Next.", "next")
        assert not DoneWord.heard_in("done", "next")
        assert not DoneWord.heard_in("next")
