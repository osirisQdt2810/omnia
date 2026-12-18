"""What a miss at Level 2 is graded: Hard by default, or Again."""

from __future__ import annotations

from omnia.plugins.reviewing.word_mastery.stages.levels.level_two import (
    MISS_AGAIN,
    MISS_HARD,
    MissGrade,
)


class TestTheMissGrade:
    def test_hard_keeps_the_cards_memory(self):
        miss = MissGrade(MISS_HARD)
        assert miss.apply(1) == 2 and miss.apply(2) is None
        assert miss.apply(3) is None and miss.apply(4) is None

    def test_again_lapses_the_card(self):
        miss = MissGrade(MISS_AGAIN)
        assert miss.apply(2) == 1 and miss.apply(1) is None and miss.apply(3) is None
