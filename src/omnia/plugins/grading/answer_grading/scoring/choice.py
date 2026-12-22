"""Pure grading of a choice or a template's quiz (Answer Grading's Choice section, ADR-094).

An answer event (:class:`~omnia.core.reviewer.answer_events.AnswerEvent`) says how many items
were right out of how many, and how long it took. Its score is the share right, less the slow
deduction when it took longer than ``slow_seconds`` per question; two marks then split the score
into Again, Hard and Good. Never Easy: picking an answer shows recognition, not recall.

The plugin then hands that score to the ease pipeline, which applies the adjustments declared
for a choice (:meth:`~omnia.core.reviewer.ease_pipeline.EasePipeline.adjust`): a Level-2 round's
reward does, a hint's penalty does not, as a declarer limits a help penalty to typed and spoken
answers (a choice is already the easy form of a question). The adjusted score is what the bands
grade.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from omnia.core.language.i18n import Text, t
from omnia.core.reviewer.answer_events import QUIZ, AnswerEvent
from omnia.core.reviewer.ease_pipeline import (
    EASE_NAMES,
    AdjustedScore,
    GraderStatus,
    GradeSource,
    MeasuredEase,
)

EASE_AGAIN = 1
EASE_HARD = 2
EASE_GOOD = 3
#: What a slow answer's deduction is called where its score shows what it paid.
SLOW = Text("slow", "chậm")


@dataclass(frozen=True)
class ChoiceBands:
    """Two marks on the share answered right, and the deduction for a slow answer.

    Attributes:
        good_from: At or above this score, Good.
        hard_from: At or above this score (below ``good_from``), Hard; below it, Again. Above
            ``good_from`` it reads as ``good_from``: there is then no Hard band.
        slow_seconds: Seconds per question after which an answer is slow; 0: never slow.
        slow_penalty: What a slow answer loses, 0..1: its score × (1 − this).
    """

    good_from: float = 0.80
    hard_from: float = 0.50
    slow_seconds: float = 10.0
    slow_penalty: float = 0.25

    @classmethod
    def from_settings(cls, settings: Any) -> ChoiceBands:
        """Read the bands off a settings object, defaulting whatever it does not carry.

        ``getattr`` rather than attribute access, as for the Typing bands: settings stored by
        another build load as they are, and a grader that raised would be the worse bug.
        """
        default = cls()

        def number(name: str, fallback: float) -> float:
            value = getattr(settings, name, fallback)
            return float(value) if isinstance(value, (int, float)) else fallback

        return cls(
            good_from=number("choice_good_from", default.good_from),
            hard_from=number("choice_hard_from", default.hard_from),
            slow_seconds=number("choice_slow_seconds", default.slow_seconds),
            slow_penalty=number("choice_slow_penalty", default.slow_penalty),
        )

    def slow(self, event: AnswerEvent) -> bool:
        """Whether ``event`` took longer than its questions are given."""
        limit_ms = self.slow_seconds * 1000.0 * event.total
        return self.slow_seconds > 0 and event.elapsed_ms > limit_ms

    def score(self, event: AnswerEvent) -> float:
        """The share right, less the slow deduction when slow; 0..1."""
        share = event.share
        if self.slow(event):
            share *= 1.0 - max(0.0, min(1.0, self.slow_penalty))
        return max(0.0, min(1.0, share))

    def ease_for(self, score: float) -> int:
        """Good, Hard or Again for ``score``; never Easy."""
        if GraderStatus.reaches(score, self.good_from):
            return EASE_GOOD
        if GraderStatus.reaches(score, min(self.hard_from, self.good_from)):
            return EASE_HARD
        return EASE_AGAIN

    def grade(self, event: AnswerEvent) -> Optional[MeasuredEase]:
        """The measured grade of ``event``; None when it asked nothing (the press decides)."""
        if not event.asked:
            return None
        score = self.score(event)
        slow = max(0.0, min(1.0, self.slow_penalty)) if self.slow(event) else 0.0
        return MeasuredEase(
            self.ease_for(score),
            score,
            GradeSource.CHOICE,
            event.share,
            ((SLOW, slow),) if slow > 0 else (),
        )

    def status(
        self,
        plugin_id: str,
        name: str,
        event: Optional[AnswerEvent],
        *,
        reports: bool,
        answer_side: bool,
        adjusted: Optional[AdjustedScore] = None,
        back_reports: bool = False,
    ) -> Optional[GraderStatus]:
        """What the Choice section will do (or did) to the card on screen; None: nothing.

        Args:
            event: The answer given on the card on screen, or None before one.
            reports: The card's template runs its own quiz; without one and without an
                event, a card is not this section's business.
            answer_side: The card is turned over. A quiz is answered on the question side, so
                with no report by now none is coming: the button decides.
            adjusted: The event's score with the showing's adjustments, the one graded; None:
                none were asked for (the score as it is).
            back_reports: The card's back runs a quiz of its own (a list to untick, rubric
                rows, a quiz finished there): turned over, its score may still come.
        """
        if event is None:
            if not reports:
                return None
            return self._waiting(
                plugin_id, name, answer_side=answer_side, back_reports=back_reports
            )
        label = t("Quiz", "Đố") if event.kind == QUIZ else t("Choice", "Chọn")
        if not event.asked:
            return GraderStatus(
                plugin_id,
                name,
                label,
                t("nothing to score", "không có gì để chấm"),
                t(
                    "The template asked nothing to score this time (a hint round); the "
                    "button you press decides.",
                    "Lần này template không hỏi gì để chấm (lượt gợi ý); nút bạn bấm "
                    "quyết định mức chấm.",
                ),
                applies=False,
            )
        score = self.score(event)
        ease = self.ease_for(adjusted.final if adjusted is not None else score)
        facts = {
            "correct": event.correct,
            "total": event.total,
            "seconds": f"{event.elapsed_ms / 1000:.1f}",
            "limit": f"{self.slow_seconds * event.total:g}",
            "deduction": f"{self.slow_penalty * 100:g}",
            "score": f"{score:.0%}",
        }
        if self.slow(event):
            reason = t(
                "{correct}/{total} right in {seconds} s, slower than {limit} s: minus "
                "{deduction}% (slow deduction) = {score}; this replaces the button you "
                "press.",
                "Đúng {correct}/{total} trong {seconds} giây, chậm hơn {limit} giây: trừ "
                "{deduction}% (trừ điểm khi chậm) = {score}; kết quả này thay cho nút bạn "
                "bấm.",
                **facts,
            )
        else:
            reason = t(
                "{correct}/{total} right in {seconds} s; this replaces the button you press.",
                "Đúng {correct}/{total} trong {seconds} giây; kết quả này thay cho nút bạn "
                "bấm.",
                **facts,
            )
        return GraderStatus(
            plugin_id,
            name,
            label,
            t("measured: {grade}", "đã đo: {grade}", grade=EASE_NAMES[ease]),
            reason,
            bands=GraderStatus.band_words(
                EASE_NAMES[EASE_AGAIN],
                [
                    (min(self.hard_from, self.good_from), EASE_NAMES[EASE_HARD]),
                    (self.good_from, EASE_NAMES[EASE_GOOD]),
                ],
            ),
        )

    @staticmethod
    def _waiting(
        plugin_id: str, name: str, *, answer_side: bool, back_reports: bool
    ) -> GraderStatus:
        """A card whose template runs its own quiz, before it reported."""
        label = t("Quiz", "Đố")
        if answer_side and back_reports:
            return GraderStatus(
                plugin_id,
                name,
                label,
                t("waiting for a quiz answer", "đang chờ trả lời bài kiểm tra"),
                t(
                    "This card's back runs its own quiz: its score will set the grade; "
                    "left as it is, the button you press decides.",
                    "Mặt sau của thẻ này tự chạy bài kiểm tra: điểm của nó sẽ quyết định "
                    "mức chấm; nếu để nguyên, nút bạn bấm quyết định mức chấm.",
                ),
            )
        if answer_side:
            return GraderStatus(
                plugin_id,
                name,
                label,
                t("no quiz score", "không có điểm bài kiểm tra"),
                t(
                    "The quiz sent no score before the card was turned over (a hint "
                    "round, or a quiz left unfinished); the button you press decides.",
                    "Bài kiểm tra không gửi điểm trước khi thẻ được lật (lượt gợi ý, "
                    "hoặc bài làm dở); nút bạn bấm quyết định mức chấm.",
                ),
                applies=False,
            )
        return GraderStatus(
            plugin_id,
            name,
            label,
            t("waiting for a quiz answer", "đang chờ trả lời bài kiểm tra"),
            t(
                "This card's template runs its own quiz; its score will set the grade.",
                "Template của thẻ này tự chạy bài kiểm tra; điểm của nó sẽ quyết định "
                "mức chấm.",
            ),
        )
