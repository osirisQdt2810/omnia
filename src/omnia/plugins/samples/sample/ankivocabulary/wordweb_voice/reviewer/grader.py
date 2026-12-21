"""Answer wordweb by voice's grade on the ease pipeline: :class:`WordwebGrader`.

Once every blank is heard, the card's score is the mean of the blanks' spoken scores, then the
showing's penalties and rewards (the pipeline's ``adjust``, as every grader takes them), read by
Voice Answer's grade bands for spoken answers on that card (through the core ``SpokenAnswers``
seam, ADR-124): a measured spoken grade, like Voice Answer's own, so the learner's press stands
only where nothing was measured. Its describer follows the walk for Grading Status: the blanks
so far ("≈ 100% · ≠ 0%"), then the grade ("≈ 100% · ≠ 0% · ⟲ 90% → 63% · Hard").
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Optional

from omnia.core.language.i18n import t
from omnia.core.reviewer.ease_pipeline import (
    EASE_NAMES,
    EasePipeline,
    GraderStatus,
    GradeSource,
    MeasuredEase,
)
from omnia.core.reviewer.spoken_answer import SpokenAnswers
from omnia.plugins.samples.sample.ankivocabulary.wordweb_voice.asking import (
    BlankWalk,
)

#: What it is called where a grade is explained (a feature name: the same in every language).
NAME = "Wordweb by voice"
#: After Answer Grading (100) and Voice Answer (105), as Step-through (110): on a wordweb card
#: answered by voice its measurement stands unless the learner moves it.
PRIORITY = 110
#: What it measures.
MEASURES = frozenset({GradeSource.SPOKEN})

#: The walk of a card's showing on screen, or None.
WalkOf = Callable[[Any], Optional[BlankWalk]]
#: Whether the card's note type grades from the blanks ("Grade the card from the blanks").
Grades = Callable[[Any], bool]


class WordwebGrader:
    """Grades a wordweb card from its blanks, and says so.

    Args:
        owner: The feature's id (it registers and describes under it).
        walk_of: The walk of a card's showing on screen.
        grades: Whether a card's note type grades from the blanks.
        ease: The ease pipeline (its ``adjust``).
        voice: Finds the spoken answers' provider now (None while Voice Answer is off).
    """

    def __init__(
        self,
        owner: str,
        walk_of: WalkOf,
        grades: Grades,
        ease: EasePipeline,
        voice: Callable[[], Optional[SpokenAnswers]] = SpokenAnswers.lookup,
    ) -> None:
        self._owner = owner
        self._walk_of = walk_of
        self._grades = grades
        self._ease = ease
        self._voice = voice

    def grade(
        self, card: Any, _ease: int, *, apply: bool = True
    ) -> Optional[MeasuredEase]:
        """The measured grade of a finished walk; None when nothing counts (the press stands)."""
        walk = self._walk_of(card)
        if walk is None or not self._grades(card):
            return None
        return self.measured(card, walk)

    def measured(self, card: Any, walk: BlankWalk) -> Optional[MeasuredEase]:
        """What the blanks grade the card at (None: not finished, or no bands to read)."""
        score = walk.mean()
        voice = self._voice()
        if score is None or voice is None:
            return None
        adjusted = self._ease.adjust(card, GradeSource.SPOKEN, score)
        ease = voice.ease_for(card, adjusted.final)
        if ease is None:
            return None
        return MeasuredEase(
            ease,
            adjusted.final,
            GradeSource.SPOKEN,
            raw_label=f"{walk.line()} →",
            adjusted=adjusted,
        )

    def line(self, card: Any, walk: BlankWalk) -> str:
        """The blanks so far, and the grade once there is one."""
        measured = self.measured(card, walk) if self._grades(card) else None
        if measured is None:
            return walk.line()
        grade = EASE_NAMES.get(int(measured), "")
        return f"{walk.line()} → {round(measured.score * 100)}% · {grade}"

    def describe(self, card: Any) -> Optional[GraderStatus]:
        """What it says of the card on screen: the blanks so far, then the grade."""
        walk = self._walk_of(card)
        if walk is None or not self._grades(card):
            return None
        voice = self._voice()
        bands = voice.bands(card) if voice is not None else ""
        reason = t(
            "Each blank is scored as you say it; the card's grade is their mean, by Voice "
            "Answer's grade bands for spoken answers.",
            "Mỗi chỗ trống được chấm khi bạn nói; điểm của thẻ là trung bình của chúng, theo "
            "các dải điểm cho câu trả lời nói của Voice Answer.",
        )
        if walk.error:
            return GraderStatus(
                self._owner,
                NAME,
                t("Blanks", "Chỗ trống"),
                t("stopped", "đã dừng"),
                walk.error,
                applies=False,
                bands=bands,
            )
        line = self.line(card, walk)
        return GraderStatus(
            self._owner,
            NAME,
            walk.line() or t("Blanks", "Chỗ trống"),
            line or t("listening", "đang nghe"),
            reason,
            bands=bands,
        )
