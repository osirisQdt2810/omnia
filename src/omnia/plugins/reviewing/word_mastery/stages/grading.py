"""Pure grading of a score a card template reports (no Anki imports).

A template that runs its own interactive check — a multiple choice, a fill-in, a "which of
these is a synonym" — knows whether the learner got it right; Anki does not. The template says
so over the bridge::

    pycmd("omnia:word_mastery:score:<correct>:<total>:<elapsed_ms>[:<card_id>]")

where ``card_id`` is ``window.omniaCard.card_id``; a report naming another card is refused.
``0`` of ``0`` says the template asked nothing to score on this showing (a hint round): the
button decides, and the grading-status label stops waiting for a quiz.

and the grade is read off that report instead of the button press, including the Good that Auto
Flip presses on a timer. That is the difference between FSRS learning how often a card was shown
and learning whether it was recalled.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Optional

from omnia.core.language.i18n import t
from omnia.core.reviewer.ease_pipeline import EASE_NAMES, GraderStatus

EASE_AGAIN = 1
EASE_HARD = 2
EASE_GOOD = 3


@dataclass(frozen=True)
class ChoicePick:
    """An option clicked on a choice card: right or wrong, and nothing more.

    Its grade is a plain ``int``, never a :class:`~omnia.core.reviewer.ease_pipeline.MeasuredEase`:
    picking among four shows recognition, not recall, so a rule of thumb later in the pipeline
    (Overdue Guard) may still weigh in on it (ADR-084, ADR-091).
    """

    card_id: int
    correct: bool

    @property
    def ease(self) -> int:
        """Good for the right option, Again for a wrong one."""
        return EASE_GOOD if self.correct else EASE_AGAIN


#: An answer slower than this is a struggle, even when it is right. A minute, not seconds: a
#: template's quiz can ask several blanks, some with several right answers to tick, and its clock
#: runs from the moment the card appears, audio included.
DEFAULT_SLOW_MS = 60_000


@dataclass(frozen=True)
class TemplateScore:
    """One interactive result, as the template reported it.

    Attributes:
        correct: Items answered right (``0 <= correct <= total``).
        total: Items asked (``>= 0``; ``0``: nothing was asked to score this time).
        elapsed_ms: How long the learner took, in milliseconds (``>= 0``).
        card_id: The card the template was showing, when it said; None when it did not.
    """

    correct: int
    total: int
    elapsed_ms: int
    card_id: Optional[int] = None

    @classmethod
    def parse(cls, data: Mapping[str, Any]) -> Optional[TemplateScore]:
        """Read a report from a bridge payload, or None when it is not a valid one.

        Accepts the compact message's positional ``args`` (``["3", "4", "5200", "1234"]``) and
        the JSON form's named keys (``{"correct": 3, "total": 4, "elapsed_ms": 5200,
        "card_id": 1234}``); ``elapsed_ms`` and ``card_id`` are optional. ``0`` of ``0`` is
        "nothing asked" (see :attr:`asked`). Anything else — a non-number, a negative, more
        right than asked — is refused: the report comes from template code a user wrote, and a
        wrong grade teaches FSRS something false.
        """
        args = data.get("args")
        if isinstance(args, Sequence) and not isinstance(args, str):
            values: list[Any] = list(args)[:4]
        else:
            values = [
                data.get("correct"),
                data.get("total"),
                data.get("elapsed_ms", 0),
                data.get("card_id"),
            ]
        if len(values) == 2:
            values.append(0)
        if len(values) == 3:
            values.append(None)
        try:
            correct, total, elapsed = (int(str(v).strip()) for v in values[:3])
            card_id = None if values[3] in (None, "") else int(str(values[3]).strip())
        except (TypeError, ValueError):
            return None
        if not 0 <= correct <= total or elapsed < 0:
            return None
        return cls(correct, total, elapsed, card_id)

    @property
    def asked(self) -> bool:
        """Whether the template asked anything; ``0`` of ``0`` grades nothing."""
        return self.total > 0

    @property
    def share(self) -> float:
        """The share answered right, 0..1 (1.0 for one choice picked right; 0.0 asked nothing).

        The score a measured grade carries (``MeasuredEase.score``): Overdue Guard keeps the
        grade of a late card only when it reaches its trust mark.
        """
        return self.correct / self.total if self.total > 0 else 0.0

    @staticmethod
    def reported_by(template_source: str) -> bool:
        """Whether a card template's source sends a score report."""
        # ponytail: only the compact form (the documented one, and what the samples use) is
        # recognised -- a template building the JSON envelope is not seen as reporting until a
        # score arrives; match '"op": "score"' too if such templates turn up.
        return "omnia:word_mastery:score" in template_source


@dataclass(frozen=True)
class ScoreGrader:
    """Maps a :class:`TemplateScore` to an ease.

    * everything right → Good — or Hard when it took longer than ``slow_ms``;
    * some right → Hard;
    * nothing right → Again;
    * nothing asked → no grade: the button decides.

    Never Easy: a template's check is a recognition test at best, and Easy would claim more
    than it measured.
    """

    slow_ms: int = DEFAULT_SLOW_MS

    def ease_for(self, score: TemplateScore) -> Optional[int]:
        """The ease for ``score``; None when it asked nothing."""
        if not score.asked:
            return None
        if score.correct == 0:
            return EASE_AGAIN
        if score.correct < score.total:
            return EASE_HARD
        if self.slow_ms > 0 and score.elapsed_ms > self.slow_ms:
            return EASE_HARD
        return EASE_GOOD

    def status(
        self,
        plugin_id: str,
        name: str,
        score: Optional[TemplateScore],
        *,
        reports_scores: bool,
        answer_side: bool = False,
    ) -> Optional[GraderStatus]:
        """What the template's quiz will do (or did) to the card on screen; None: nothing.

        Args:
            score: The report staged for this card, or None before one arrives.
            reports_scores: Whether the card's template sends reports at all; a card whose
                template does not is not this grader's business, so it is not listed.
            answer_side: The card is turned over. A quiz is answered on the question side, so
                with no report by now none is coming: the button decides, nothing is awaited.
        """
        if score is None:
            if not reports_scores:
                return None
            if answer_side:
                return GraderStatus(
                    plugin_id,
                    name,
                    t("Quiz", "Đố"),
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
                t("Quiz", "Đố"),
                t("waiting for a quiz answer", "đang chờ trả lời bài kiểm tra"),
                t(
                    "This card's template runs its own quiz; its score will set the grade.",
                    "Template của thẻ này tự chạy bài kiểm tra; điểm của nó sẽ quyết định "
                    "mức chấm.",
                ),
            )
        ease = self.ease_for(score)
        if ease is None:
            return GraderStatus(
                plugin_id,
                name,
                t("Quiz", "Đố"),
                t("nothing to score", "không có gì để chấm"),
                t(
                    "The template asked nothing to score this time (a hint round); the "
                    "button you press decides.",
                    "Lần này template không hỏi gì để chấm (lượt gợi ý); nút bạn bấm "
                    "quyết định mức chấm.",
                ),
                applies=False,
            )
        facts = {
            "correct": score.correct,
            "total": score.total,
            "seconds": f"{score.elapsed_ms / 1000:.1f}",
            "slow": f"{self.slow_ms / 1000:g}",
        }
        if score.correct == score.total and ease == EASE_HARD:
            reason = t(
                "{correct}/{total} right in {seconds} s, slower than {slow} s; this "
                "replaces the button you press.",
                "Đúng {correct}/{total} trong {seconds} giây, chậm hơn {slow} giây; kết quả "
                "này thay cho nút bạn bấm.",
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
            t("Quiz", "Đố"),
            t("measured: {grade}", "đã đo: {grade}", grade=EASE_NAMES[ease]),
            reason,
        )
