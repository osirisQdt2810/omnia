"""``is_sign_off``: the closing words a speech model also writes for silence."""

from __future__ import annotations

import pytest

from omnia.core.reviewer.voice_input.spoken.position import is_sign_off


class TestIsSignOff:
    @pytest.mark.parametrize("text", ["Thank you.", "thanks", "Bye!"])
    def test_a_sign_off_alone_is_one(self, text):
        assert is_sign_off(text)

    @pytest.mark.parametrize("text", ["", "Two. Thank you.", "Thank you all"])
    def test_anything_more_or_nothing_is_not(self, text):
        assert not is_sign_off(text)
