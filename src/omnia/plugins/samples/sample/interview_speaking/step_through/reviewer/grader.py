"""Step-through's grade on the ease pipeline: :class:`StepGrader` (its own grader, ADR-112).

A stepped card is graded from its parts once the walk is finished: the parts' weighted score,
then the showing's penalties and rewards (the pipeline's adjust, as every grader takes them), read by
its bands. Its measured grade says what it was read off: a spoken answer when a part was said,
else a typed one, else a choice. Its describer says the parts so far on the question
("① 100% · ② 80%"), and the parts and the grade once they are in ("① 100% · ② 80% → 64% ·
Hard"), so Grading Status' label follows the walk.

With "Remember weak parts" on, the answer saves each part's score in the card's custom data with
the review itself (``reviewer_will_answer_card``), so an Undo takes it back.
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
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.interview_speaking.step_through.asking import (
    CHOICE as CHOICE_FORM,
)
from omnia.plugins.samples.sample.interview_speaking.step_through.asking import (
    KEY,
    WeakParts,
)
from omnia.plugins.samples.sample.interview_speaking.step_through.flow import StepState
from omnia.plugins.samples.sample.interview_speaking.step_through.scoring import (
    SAID,
    TYPED,
    CardScore,
)

#: What it is called where a grade is explained (a feature name: the same in every language).
NAME = "Step-through"
#: Where it grades: after Answer Grading (100) and Voice Answer (105), so on a stepped card its
#: measurement is the one that stands unless the learner moves it.
PRIORITY = 110
#: What it can measure.
MEASURES = frozenset({GradeSource.SPOKEN, GradeSource.TYPED, GradeSource.CHOICE})

#: The walk of a card's showing on screen, or None.
StateOf = Callable[[Any], Optional[StepState]]


class StepGrader:
    """Grades a stepped card from its parts, and says so.

    Args:
        owner: The feature's id (it registers and describes under it).
        state_of: The walk of a card's showing on screen.
        ease: The ease pipeline (its ``adjust``).
        remember: "Remember weak parts" is on.
    """

    def __init__(
        self, owner: str, state_of: StateOf, ease: EasePipeline, remember: bool
    ) -> None:
        self._owner = owner
        self._state_of = state_of
        self._ease = ease
        self._remember = remember

    def grade(
        self, card: Any, _ease: int, *, apply: bool = True
    ) -> Optional[MeasuredEase]:
        """The measured grade of a finished walk; None when nothing counts (the press stands)."""
        state = self._state_of(card)
        if state is None or not state.finished:
            return None
        return self.measured(card, state)

    def measured(self, card: Any, state: StepState) -> Optional[MeasuredEase]:
        """What the walk's parts grade the card at (None: no part counts)."""
        card_score = state.card_score()
        score = card_score.score
        if score is None:
            return None
        source = self.source_of(state)
        adjusted = self._ease.adjust(card, source, score)
        return MeasuredEase(
            CardScore.ease_for(adjusted.final),
            adjusted.final,
            source,
            raw_label=f"{card_score.line()} →",
            adjusted=adjusted,
        )

    @staticmethod
    def source_of(state: StepState) -> GradeSource:
        """What the grade is read off: speech when a part was said, else typing, else a pick."""
        kinds = {score.kind for score in state.scores() if score.scored}
        if SAID in kinds:
            return GradeSource.SPOKEN
        if TYPED in kinds:
            return GradeSource.TYPED
        if any(asked.form == CHOICE_FORM for asked in state.asked):
            return GradeSource.CHOICE
        return GradeSource.TYPED

    def describe(self, card: Any) -> Optional[GraderStatus]:
        """What it says of the card on screen: the parts so far, then the grade."""
        state = self._state_of(card)
        if state is None:
            return None
        bands = CardScore.bands()
        card_score = state.card_score()
        label = t("Parts", "Phần")
        if not state.measures:
            return GraderStatus(
                self._owner,
                NAME,
                label,
                t("not scored", "không chấm"),
                t(
                    "Nothing measures these parts (Voice Answer and Memory Stages are off): "
                    "your press stands.",
                    "Không gì đo được các phần này (Voice Answer và Memory Stages đang tắt): "
                    "nút bạn nhấn được giữ nguyên.",
                ),
                applies=False,
                bands=bands,
            )
        reason = t(
            "Each part is scored as you reveal it; the card's grade is their score, each "
            "weighted by its words.",
            "Mỗi phần được chấm khi bạn mở nó; điểm của thẻ là điểm các phần, mỗi phần tính "
            "theo số từ của nó.",
        )
        measured = self.measured(card, state) if state.finished else None
        if measured is not None:
            grade = EASE_NAMES.get(int(measured), "")
            words = card_score.words(measured.score, int(measured))
            state_words = f"{round(measured.score * 100)}% · {grade}"
            return GraderStatus(
                self._owner, NAME, words, state_words, reason, bands=bands
            )
        line = card_score.line()
        return GraderStatus(
            self._owner,
            NAME,
            line or label,
            line or t("on", "đang bật"),
            reason,
            bands=bands,
        )

    def stage_weak_parts(
        self, ease_tuple: tuple[bool, int], reviewer: Any, card: Any
    ) -> tuple[bool, int]:
        """``reviewer_will_answer_card``: keep the parts' scores with the review (a filter that
        only watches: the answer goes on unchanged)."""
        proceed, ease = ease_tuple
        if not proceed or not self._remember or card is None:
            return ease_tuple
        state = self._state_of(card)
        if state is None or not state.finished or not state.measures:
            return ease_tuple
        value = WeakParts.encode(state.last_scores())
        anki_compat.stage_answer_custom_data(reviewer, int(ease), KEY, value)
        return ease_tuple
