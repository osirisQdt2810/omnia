"""What the journey preview says of one review: its numbers, what the last answer did, and why.

Pure: no ``aqt``/``anki`` imports; the words are in Omnia's language when asked for.

* the line: ``Review 3 · day 2 · S = 2.3 d · R = 91 % · Form: cue (Fill blanks) · Front: as
  written · Back: as written`` (and ``· secure`` once the card is);
* what the answer before did: ``Again → S = 2.1 d → back to choice``;
* the reason, in one plain line: ``S < 7 days → cue``, ``R ≥ 85 % and S ≥ 7 days → type``;
* the grade buttons' words: ``Again``, and how long each makes the card wait (``10m``, ``3d``).
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Optional

from omnia.core.language.i18n import t
from omnia.core.reviewer.ease_pipeline import EASE_NAMES
from omnia.gui.reviewing.word_mastery.journey.fsrs import Grade
from omnia.gui.reviewing.word_mastery.journey.scheduler import DAY
from omnia.gui.reviewing.word_mastery.journey.simulation import (
    RANK,
    JourneyStep,
    Reason,
)
from omnia.plugins.reviewing.word_mastery.stages.forms import AnswerForm, FormPolicy
from omnia.plugins.reviewing.word_mastery.stages.template_spec import SwapPair


class StepCaption:
    """Says one :class:`~.simulation.JourneyStep` in words, for a note type's thresholds.

    Args:
        policy: The thresholds the reasons quote.
        styles: Each hint style's name, by its stored value (``fill_blanks``: "Fill blanks").
    """

    def __init__(self, policy: FormPolicy, styles: Mapping[str, str]) -> None:
        self._policy = policy
        self._styles = styles

    def line(self, step: JourneyStep) -> str:
        """The review's numbers and how it is asked, as one line."""
        parts = [
            t("Review {n}", "Lượt ôn {n}", n=step.review),
            t("day {d}", "ngày {d}", d=step.day),
        ]
        if step.review == 1:
            parts.append(t("a new card", "thẻ mới"))
        else:
            parts.append(t("S = {s} d", "S = {s} ngày", s=_days(step.stability)))
            parts.append(t("R = {r} %", "R = {r} %", r=_percent(step.recall)))
        parts.append(t("Form: {form}", "Dạng: {form}", form=self._form(step)))
        parts.append(
            t("Front: {side}", "Mặt trước: {side}", side=_side(step.plan.front_swap))
        )
        parts.append(
            t("Back: {side}", "Mặt sau: {side}", side=_side(step.plan.back_swap))
        )
        if step.secure:
            parts.append(t("secure", "vững"))
        return " · ".join(parts)

    def happened(self, step: JourneyStep) -> str:
        """What the answer before ``step`` did: its grade, the memory left, the form now.

        Empty at the first review, which no answer led to.
        """
        if step.answered is None or step.before is None:
            return ""
        to = self._level(step)
        if RANK[step.level] < RANK[step.before]:
            moved = t("back to {to}", "lùi về {to}", to=to)
        elif RANK[step.level] > RANK[step.before]:
            moved = t("up to {to}", "lên {to}", to=to)
        else:
            moved = t("stays at {to}", "vẫn ở {to}", to=to)
        return t(
            "{grade} → S = {s} d → {moved}",
            "{grade} → S = {s} ngày → {moved}",
            grade=self.grade(step.answered),
            s=_days(step.stability),
            moved=moved,
        )

    @staticmethod
    def grade(grade: Grade) -> str:
        """A grade's name, as Anki's button says it (Anki's words stay English)."""
        return EASE_NAMES[int(grade)]

    @staticmethod
    def wait(minutes: float) -> str:
        """How long an answer makes the card wait, as Anki writes it: ``10m``, ``3d``, ``1.5mo``."""
        if minutes < 60:
            return t("{n}m", "{n} phút", n=max(1, round(minutes)))
        if minutes < DAY:
            return t("{n}h", "{n} giờ", n=_one_decimal(minutes / 60))
        days = minutes / DAY
        if days < 30:
            return t("{n}d", "{n} ngày", n=round(days))
        if days < 365:
            return t("{n}mo", "{n} tháng", n=_one_decimal(days / (365 / 12)))
        return t("{n}y", "{n} năm", n=_one_decimal(days / 365))

    def why(self, step: JourneyStep) -> str:
        """Why the review is asked at its level, in one plain line."""
        policy = self._policy
        to = self._level(step)
        reason = step.reason
        if reason is Reason.NEW:
            return t("A new card → {to}", "Thẻ mới → {to}", to=to)
        if reason is Reason.LEARNING:
            return t(
                "Still in its learning steps → {to}",
                "Vẫn trong các bước học → {to}",
                to=to,
            )
        if reason is Reason.RELEARNING:
            return t(
                "Relearning after a lapse → {to}",
                "Học lại sau khi quên → {to}",
                to=to,
            )
        if reason is Reason.LOW_RECALL:
            return t(
                "R < {r} % → {to}",
                "R < {r} % → {to}",
                r=_percent(policy.choice_below),
                to=to,
            )
        if reason is Reason.SHORT_MEMORY:
            return t(
                "S < {s} days → {to}",
                "S < {s} ngày → {to}",
                s=_days(policy.type_stability_days),
                to=to,
            )
        if reason is Reason.LOW_FOR_TYPE:
            return t(
                "R < {r} % → {to}",
                "R < {r} % → {to}",
                r=_percent(policy.type_retrievability),
                to=to,
            )
        if reason is Reason.TYPE:
            return t(
                "R ≥ {r} % and S ≥ {s} days → {to}",
                "R ≥ {r} % và S ≥ {s} ngày → {to}",
                r=_percent(policy.type_retrievability),
                s=_days(policy.type_stability_days),
                to=to,
            )
        return t(
            "Kept at {to}: only Again lowers the form",
            "Giữ ở {to}: chỉ Again mới hạ dạng hỏi",
            to=to,
        )

    def _form(self, step: JourneyStep) -> str:
        """How the review asks: choice, cue (its hint's style) or type; nothing when self-asking."""
        form = step.plan.form
        if form is None:
            return t("none, the card asks itself", "không có, thẻ tự hỏi")
        if form is AnswerForm.CUE and step.plan.hint is not None:
            style = self._styles.get(step.plan.hint.value, step.plan.hint.value)
            return t("cue ({style})", "cue ({style})", style=style)
        return _form_name(form)

    @staticmethod
    def _level(step: JourneyStep) -> str:
        """What the reason leads to: the form, or for a self-asking card, its level."""
        if step.plan.form is not None:
            return _form_name(step.plan.form)
        if step.level is AnswerForm.TYPE:
            return t("the type level", "mức gõ")
        return t("below the type level", "dưới mức gõ")


def _form_name(form: AnswerForm) -> str:
    if form is AnswerForm.TYPE:
        return t("type", "gõ")
    return str(form.value)  # choice, cue: the same words in both languages


def _side(pair: Optional[SwapPair]) -> str:
    """A side as asked: as written, or the field swapped in for another."""
    if pair is None:
        return t("as written", "giữ nguyên")
    return t(
        "{source} → {target}",
        "{source} → {target}",
        source=pair.source,
        target=pair.target,
    )


def _days(days: float) -> str:
    """Days with one decimal, without a trailing ``.0`` (7, 2.3)."""
    return _one_decimal(days)


def _one_decimal(value: float) -> str:
    return f"{value:.1f}".removesuffix(".0")


def _percent(share: float) -> int:
    return round(share * 100)
