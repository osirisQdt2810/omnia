"""Idea by Idea's grade on the ease pipeline: :class:`LessonGrader`.

Once the card is over, its grade comes from its ideas' (:class:`~..marking.LessonMark`: the lowest,
their average or the share right, as the learner chose), a measured grade like theirs: the press stands only where nothing was graded, and
on a card whose page says that the learner grades it. Its
describer follows the walk for Grading Status: ``Lesson: Name Good · Day Again → Again``.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Optional

from omnia.core.language.i18n import Text, t, tr
from omnia.core.reviewer.ease_pipeline import (
    GraderStatus,
    GradeSource,
    MeasuredEase,
)
from omnia.plugins.samples.sample.shared_features.lesson_walk.marking import (
    AVERAGE,
    LOWEST,
    SHARE,
    WORDS,
    LessonWalk,
)
from omnia.plugins.samples.sample.shared_features.lesson_walk.reviewer.judge import (
    IdeaJudge,
)

#: What it is called where a grade is explained (a feature name: the same in every language).
NAME = "Idea by Idea"
#: After Answer Grading (100) and Voice Answer (105), before Overdue Guard (200), as the other
#: features that ask a card themselves.
PRIORITY = 110
#: What it can measure.
MEASURES = frozenset({GradeSource.TYPED, GradeSource.CHOICE, GradeSource.SPOKEN})

#: Why the card has its grade, by what it is made of.
DECIDED = {
    LOWEST: Text(
        "The card gets its lowest idea's grade: {named}.",
        "Thẻ nhận điểm của ý thấp nhất: {named}.",
    ),
    AVERAGE: Text(
        "The card gets the average of its ideas' grades.",
        "Thẻ nhận trung bình điểm của các ý.",
    ),
    SHARE: Text(
        "The card is graded by the share of its ideas you got right: {named}.",
        "Thẻ được chấm theo tỉ lệ ý bạn làm đúng: {named}.",
    ),
    WORDS: Text(
        "The card is graded by the share of its words you got right: {named}.",
        "Thẻ được chấm theo tỉ lệ từ bạn làm đúng: {named}.",
    ),
}
#: What will grade it, while it is under way.
COMING = {
    LOWEST: Text(
        "Each idea is graded as you answer it; the card gets the lowest grade.",
        "Mỗi ý được chấm khi bạn trả lời; thẻ nhận điểm thấp nhất.",
    ),
    AVERAGE: Text(
        "Each idea is graded as you answer it; the card gets the average.",
        "Mỗi ý được chấm khi bạn trả lời; thẻ nhận điểm trung bình.",
    ),
    SHARE: Text(
        "Each idea is judged as you answer it; the share you get right grades the card.",
        "Mỗi ý được xét khi bạn trả lời; tỉ lệ ý đúng chấm điểm thẻ.",
    ),
    WORDS: Text(
        "Each idea is judged as you answer it; the share of all words you get right grades the "
        "card.",
        "Mỗi ý được xét khi bạn trả lời; tỉ lệ từ đúng trên mọi từ chấm điểm thẻ.",
    ),
}


class LessonGrader:
    """Grades a lesson card from its ideas, and says so.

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
        """What its ideas come to; None when nothing graded the card (the press stands), or the
        learner is to grade it."""
        walk = self._walk_of(card)
        if walk is None or walk.self_graded:
            return None
        found = IdeaJudge.of_card(card, walk).grade()
        if found is None:
            return None
        named, ease = found
        return MeasuredEase(
            int(ease),
            ease.score,
            ease.source,
            ease.raw,
            ease.deductions,
            raw_label=named,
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
        mark = IdeaJudge.of_card(card, walk)
        found = mark.grade()
        by = walk.grade_by
        if found is not None:
            reason = tr(DECIDED[by].format(named=found.named))
        elif mark.waits:
            reason = t(
                "An answer has no ticks yet. Tick it for a grade, or press a button yourself.",
                "Có câu trả lời chưa được đánh dấu. Hãy đánh dấu để có điểm, hoặc tự nhấn nút.",
            )
        elif mark.over and by in (SHARE, WORDS) and any(m.graded for m in walk.marks):
            reason = t(
                "Answer Grading is off for this card, so nothing grades the share you got "
                "right: the button you press decides.",
                "Answer Grading đang tắt cho thẻ này, nên không gì chấm tỉ lệ đúng: nút bạn "
                "nhấn quyết định mức chấm.",
            )
        elif mark.over:
            reason = t(
                "Nothing graded these ideas: the button you press decides.",
                "Không gì chấm các ý này: nút bạn nhấn quyết định mức chấm.",
            )
        else:
            reason = tr(COMING[by])
        return GraderStatus(
            self._owner,
            NAME,
            t("Lesson", "Bài học"),
            mark.line() or t("on", "đang bật"),
            reason,
            applies=found is not None or not mark.over,
        )
