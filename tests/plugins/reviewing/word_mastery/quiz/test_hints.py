"""Cue styles and their penalties (pure)."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.word_mastery.quiz import (
    CuePenalties,
    HintMaker,
    HintStyle,
)

_MAKER = HintMaker()


def _letters(hint: str) -> list[str]:
    return [c for c in hint if c not in " "]


class TestStyles:
    def test_first_and_last(self):
        assert (
            _MAKER.hint(HintStyle.FIRST_LAST, "resilient", "s") == "r _ _ _ _ _ _ _ t"
        )
        assert _MAKER.hint(HintStyle.FIRST_LAST, "bounce back", "s") == (
            "b _ _ _ _ e   b _ _ k"
        )

    def test_first_half(self):
        assert (
            _MAKER.hint(HintStyle.FIRST_HALF, "resilient", "s") == "r e s i _ _ _ _ _"
        )
        assert _MAKER.hint(HintStyle.FIRST_HALF, "bounce back", "s") == (
            "b o u _ _ _   b a _ _"
        )

    def test_fill_blanks_keeps_the_ends_and_hides_about_half_the_middle(self):
        hint = _MAKER.hint(HintStyle.FILL_BLANKS, "resilient", "s")
        letters = hint.split(" ")
        assert letters[0] == "r" and letters[-1] == "t"
        assert letters.count("_") == 4
        for shown, real in zip(letters, "resilient", strict=True):
            assert shown in (real, "_")

    def test_scramble_keeps_the_word_order_and_the_letters(self):
        hint = _MAKER.hint(HintStyle.SCRAMBLE, "bounce back", "s")
        first, second = hint.split("   ")
        assert sorted(first.split(" ")) == sorted("bounce")
        assert sorted(second.split(" ")) == sorted("back")
        assert first.replace(" ", "") != "bounce" or second.replace(" ", "") != "back"

    @pytest.mark.parametrize("style", list(HintStyle))
    def test_the_same_seed_gives_the_same_hint(self, style):
        assert _MAKER.hint(style, "resilient", "7:3") == _MAKER.hint(
            style, "resilient", "7:3"
        )


class TestChoose:
    def test_a_short_answer_gets_no_hint(self):
        assert _MAKER.choose("random", "up", "s") is None
        assert _MAKER.choose("scramble", "up", "s") is None

    def test_random_skips_first_half_and_scramble_for_three_or_four_letters(self):
        picked = {_MAKER.choose("random", "back", str(i)) for i in range(200)}
        assert picked == {HintStyle.FILL_BLANKS, HintStyle.FIRST_LAST}

    def test_random_uses_every_style_on_a_long_answer(self):
        picked = {_MAKER.choose("random", "resilient", str(i)) for i in range(200)}
        assert picked == set(HintStyle)

    def test_a_set_style_is_kept_and_an_unknown_one_is_random(self):
        assert _MAKER.choose("scramble", "resilient", "s") is HintStyle.SCRAMBLE
        assert _MAKER.choose("sing", "resilient", "s") in set(HintStyle)
        assert _MAKER.choose("random", "resilient", "s") == _MAKER.choose(
            "random", "resilient", "s"
        )


class TestPenalties:
    def test_defaults(self):
        penalties = CuePenalties.of(None)
        assert penalties.for_style(HintStyle.FIRST_LAST) == 0.03
        assert penalties.for_style(HintStyle.FILL_BLANKS) == 0.05
        assert penalties.for_style(HintStyle.FIRST_HALF) == 0.08
        assert penalties.for_style(HintStyle.SCRAMBLE) == 0.10

    def test_read_leniently(self):
        penalties = CuePenalties.of(
            {
                "scramble": 0.2,
                "first_half": "lots",
                "fill_blanks": 4,
                "first_last": True,
            }
        )
        assert penalties.for_style(HintStyle.SCRAMBLE) == 0.2
        assert penalties.for_style(HintStyle.FIRST_HALF) == 0.08
        assert penalties.for_style(HintStyle.FILL_BLANKS) == 1.0
        assert penalties.for_style(HintStyle.FIRST_LAST) == 0.03
