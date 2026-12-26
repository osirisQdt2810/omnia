"""Idea by Idea's grade on the ease pipeline: :class:`LessonGrader`.

Once the card is over, its grade is its lowest idea's (:class:`~..marking.LessonMark`), a measured
grade like the one that idea got: the learner's press stands only where nothing was graded, and
on a card whose page says that the learner grades it. Its
describer follows the walk for Grading Status: ``Lesson: Name Good · Day Again → Again``.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Optional

from omnia.core.language.i18n import t
from omnia.core.reviewer.ease_pipeline import (
    GraderStatus,
    GradeSource,
    MeasuredEase,
)
from omnia.plugins.samples.sample.shared_features.lesson_walk.marking import (
    LessonMark,
    LessonWalk,
)

#: What it is called where a grade is explained (a feature name: the same in every language).
NAME = "Idea by Idea"
#: After Answer Grading (100) and Voice Answer (105), before Overdue Guard (200), as the other
#: features that ask a card themselves.
PRIORITY = 110
#: What it can measure.
MEASURES = frozenset({GradeSource.TYPED, GradeSource.CHOICE, GradeSource.SPOKEN})


class LessonGrader:
    """Grades a lesson card at its lowest idea, and says so.

    Args:
        owner: The feature's id.
        walk_of: The walk of a card's showing on screen.
    """

    def __init__(
        self, owner: str, walk_of: Callable[[Any], Optional[LessonWalk]]
    ) -> None:
        self._owner = owner
        self._walk_of = walk_of

    def grade(
        self, card: Any, _ease: int, *, apply: bool = True
    ) -> Optional[MeasuredEase]:
        """The lowest idea's grade; None when nothing graded the card (the press stands), or the
        learner is to grade it."""
        walk = self._walk_of(card)
        if walk is None or walk.self_graded:
            return None
        lowest = LessonMark(walk).lowest()
        if lowest is None:
            return None
        label, ease = lowest
        return MeasuredEase(
            int(ease),
            ease.score,
            ease.source,
            ease.raw,
            ease.deductions,
            raw_label=f"“{label}”",
            adjusted=ease.adjusted,
        )

    def describe(self, card: Any) -> Optional[GraderStatus]:
        """What it says of the card on screen: the ideas so far, then the grade."""
        walk = self._walk_of(card)
        if walk is not None and walk.self_graded:
            return GraderStatus(
                self._owner,
                NAME,
                t("Lesson", "Bài học"),
                t("you grade it", "bạn tự chấm"),
                t(
                    "You grade this card: its back suggests a button, and nothing changes the "
                    "one you press.",
                    "Bạn tự chấm thẻ này: mặt sau gợi ý một nút, và không gì đổi nút bạn nhấn.",
                ),
                applies=False,
            )
        if walk is None or not walk.ideas:
            return None
        mark = LessonMark(walk)
        lowest = mark.lowest()
        if lowest is not None:
            reason = t(
                "The card gets its lowest idea's grade: “{label}”.",
                "Thẻ nhận điểm của ý thấp nhất: “{label}”.",
                label=lowest[0],
            )
        elif mark.waits:
            reason = t(
                "An answer has no ticks yet. Tick it for a grade, or press a button yourself.",
                "Có câu trả lời chưa được đánh dấu. Hãy đánh dấu để có điểm, hoặc tự nhấn nút.",
            )
        elif mark.over:
            reason = t(
                "Nothing graded these ideas: the button you press decides.",
                "Không gì chấm các ý này: nút bạn nhấn quyết định mức chấm.",
            )
        else:
            reason = t(
                "Each idea is graded as you answer it; the card gets the lowest grade.",
                "Mỗi ý được chấm khi bạn trả lời; thẻ nhận điểm thấp nhất.",
            )
        return GraderStatus(
            self._owner,
            NAME,
            t("Lesson", "Bài học"),
            mark.line() or t("on", "đang bật"),
            reason,
            applies=lowest is not None or not mark.over,
        )
