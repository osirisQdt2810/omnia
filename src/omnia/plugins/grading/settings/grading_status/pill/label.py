"""Pure logic of the grading-status label (no Anki imports — unit-testable).

The label answers one question the learner kept asking: *which of my plugins is changing this
card's grade, and to what?* Everything it says comes from the ease pipeline — the graders'
own descriptions (:class:`~omnia.core.reviewer.ease_pipeline.GraderStatus`), a preview fold on
the answer side and the trace of the last real answer — so this module only decides how to
SAY it. :class:`GradingReport` turns those into the JSON payload the reviewer JS draws.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Optional

from omnia.core.language.i18n import Text, t, tr
from omnia.core.reviewer.bottom_bar import BAR_PLACEMENTS, BOTTOM_BAR, ButtonLook
from omnia.core.reviewer.ease_pipeline import (
    EASE_NAMES,
    EaseDecision,
    GraderStatus,
    GradeSource,
)
from omnia.core.reviewer.side import ANSWER, QUESTION

#: Where the label may sit: Anki's bottom bar after Edit (the default), or a corner of the card.
POSITIONS = BAR_PLACEMENTS.values
DEFAULT_POSITION = BOTTOM_BAR
#: The label's symbol, in the bar and in a corner (``pill.js``) alike.
ICON = "⚖"

_NOTHING_APPLIES = Text("your press stands", "nút bạn nhấn được giữ nguyên")
_NO_GRADERS = Text(
    "No grading feature is on, so nothing changes your grade: "
    "the button you press stands.",
    "Không có tính năng chấm điểm nào đang bật, nên không gì đổi điểm của bạn: "
    "nút bạn nhấn được giữ nguyên.",
)
#: The tip of a dimmed row: a feature that is on but does nothing to this card.
_NOT_ACTING = Text("Not acting on this card.", "Không tác động lên thẻ này.")
_VERDICT = Text("→ {grade} by {name}", "→ {grade} do {name}")
_LAST_CARD = Text("Last card: {grade} by {name}", "Thẻ trước: {grade} do {name}")
_LAST_CARD_FROM = Text(
    "Last card: {grade} by {name}, from {source}",
    "Thẻ trước: {grade} do {name}, từ {source}",
)
_GRADED_BY = Text("Graded by {name} ({source})", "Chấm bởi {name} ({source})")
_GRADED_BY_PRESS = Text("Graded by your press", "Chấm theo nút bạn nhấn")
#: A grader's row whose measurement a grader lower in the order replaced (ADR-104).
_REPLACED = Text("replaced by {name}", "bị {name} thay thế")
_HELP_DEDUCTION = Text("Help deduction: {percent}%", "Trừ điểm trợ giúp: {percent}%")
_BANDS = Text("Bands: {bands}", "Các dải: {bands}")


def normalize_position(value: Any) -> str:
    """``value`` when it names the bottom bar or a corner, else the bottom bar.

    Translated, never rejected: the setting is synced, and a value written by a newer build (or
    by hand) must still put the label somewhere (ADR-024).
    """
    return BAR_PLACEMENTS.normalize(value)


@dataclass(frozen=True)
class GradingReport:
    """What the label says about the card on one side of the reviewer.

    Attributes:
        side: :data:`QUESTION` or :data:`ANSWER`.
        statuses: Every active grader's description, in pipeline order.
        names: Plugin id -> display name, for a decision step whose plugin did not describe
            itself (a transformer without a describer).
        preview: Answer side only — a non-destructive fold of the ease the card would get.
        last: Question side only — the trace of the previous card's real answer.
        last_reason: The deciding grader's reason as it was shown for that previous card.
        order_warning: What looks wrong in the order the grade is decided in (a rule moved
            before a grader), or ``""``.
        order_warning_after: The rule the warning is about: drawn under its row.
    """

    side: str
    statuses: tuple[GraderStatus, ...]
    names: Mapping[str, str] = field(default_factory=dict)
    preview: Optional[EaseDecision] = None
    last: Optional[EaseDecision] = None
    last_reason: str = ""
    order_warning: str = ""
    order_warning_after: str = ""

    def payload(self, *, position: Any, compact: bool) -> dict[str, Any]:
        """The JSON-ready object the reviewer script renders, in the interface language.

        Every word is resolved here (``tr``): the reviewer script only places what it is given.
        ``bar`` says the label is the bottom bar's button, so the script draws only its panel.
        """
        place = normalize_position(position)
        return {
            "position": place,
            "bar": place == BOTTOM_BAR,
            "compact": bool(compact),
            "side": self.side,
            "headline": self.headline(),
            "title": (
                t("This card will be graded", "Thẻ này sẽ được chấm")
                if self.side == ANSWER
                else t("Grading on this card", "Chấm điểm trên thẻ này")
            ),
            "graders": [
                {
                    "id": s.plugin_id,
                    "name": tr(s.name),
                    "state": tr(s.state),
                    "reason": tr(s.reason),
                    "applies": s.applies,
                    "tip": (
                        (tr(_BANDS.format(bands=s.bands)) if s.bands else "")
                        if s.applies
                        else tr(_NOT_ACTING)
                    ),
                }
                for s in self.statuses
            ],
            "scores": self.score_lines(),
            "note": "" if self.statuses else tr(_NO_GRADERS),
            "last": self.last_line(),
            "graded": self.graded_line(),
            "penalty": self.penalty_line(),
            "orderWarning": (
                {"after": self.order_warning_after, "text": tr(self.order_warning)}
                if self.order_warning
                else None
            ),
        }

    def bar_look(self, *, compact: bool) -> ButtonLook:
        """The label as a button in Anki's bottom bar: the icon, and the headline unless compact.

        The headline is also its tip, which is the button's accessible name: hovering a panel
        button opens the details panel (which carries the headline too) rather than a tip, so
        an icon-only button is still named.
        """
        headline = self.headline()
        return ButtonLook(ICON, "" if compact else headline, tip=headline)

    def is_empty(self) -> bool:
        """Nothing to say: no grader is on and no previous card to report, so no label."""
        return not self.statuses and self.last_line() is None

    def headline(self) -> str:
        """The pill's text: who acts on the question side, the outcome on the answer side."""
        if self.side == ANSWER:
            return self.verdict()
        labels = [tr(s.label) for s in self.statuses if s.applies]
        return " · ".join(labels) if labels else tr(_NOTHING_APPLIES)

    def verdict(self) -> str:
        """``"→ Hard by Overdue Guard"``: the grade this card is about to get, and from whom."""
        if self.preview is None:
            return tr(_NOTHING_APPLIES)
        grade = EASE_NAMES.get(self.preview.final, str(self.preview.final))
        step = self.preview.decided_by
        if step is not None:
            return tr(_VERDICT.format(grade=grade, name=self._name(step.plugin_id)))
        presser = self.presser()
        if presser is not None:
            return tr(_VERDICT.format(grade=grade, name=presser.name))
        return f"→ {tr(_NOTHING_APPLIES)}"

    def graded_line(self) -> str:
        """Answer side: whose measurement stood (``"Graded by Voice Answer (a spoken
        answer)"``: the last grader that measured, ADR-104), or the press; ``""`` on the
        question side."""
        if self.side != ANSWER or self.preview is None:
            return ""
        graded = self.preview.graded
        if graded is None or graded.source is None:
            return tr(_GRADED_BY_PRESS)
        return tr(
            _GRADED_BY.format(
                name=self._name(graded.plugin_id), source=graded.source.label
            )
        )

    def score_lines(self) -> list[str]:
        """Answer side: each grader's score and each rule's change on the way to the grade.

        ``"Voice Answer: 100% − self-correction 25% = 75% → Hard"``, ``"Overdue Guard: Good →
        Hard"``, in fold order, from the preview's own record (the graders say nothing else).
        A measurement a later grader replaced says so: ``"Answer Grading: 100% → Easy
        (replaced by Voice Answer)"``.
        """
        if self.side != ANSWER or self.preview is None:
            return []
        lines = []
        for step in self.preview.steps:
            words = step.words()
            if not words:
                continue
            later = self.preview.replaced_by(step)
            if later is not None:
                replaced = _REPLACED.format(name=self._name(later.plugin_id))
                words = f"{words} ({tr(replaced)})"
            lines.append(f"{self._name(step.plugin_id)}: {words}")
        return lines

    def penalty_line(self) -> str:
        """Answer side: the help deduction the grade paid, when there was one.

        Only a typed or spoken answer pays it (a click and a quiz never do), so a penalty
        declared for a card graded any other way is not shown.
        """
        if self.side != ANSWER or self.preview is None or self.preview.penalty <= 0:
            return ""
        graded = self.preview.graded
        if graded is None or graded.source not in (
            GradeSource.TYPED,
            GradeSource.SPOKEN,
        ):
            return ""
        return tr(_HELP_DEDUCTION.format(percent=f"{self.preview.penalty * 100:g}"))

    def presser(self) -> Optional[GraderStatus]:
        """The active grader that presses a button for the learner (Auto Flip), if any."""
        return self.presser_of(self.statuses)

    @staticmethod
    def presser_of(statuses: Sequence[GraderStatus]) -> Optional[GraderStatus]:
        """The first of ``statuses`` that applies and presses a button for the learner."""
        return next((s for s in statuses if s.applies and s.presses is not None), None)

    def last_line(self) -> Optional[dict[str, str]]:
        """``{"text", "reason"}`` for the previous card, when a grader decided its grade."""
        if self.side != QUESTION or self.last is None:
            return None
        step = self.last.decided_by
        if step is None:
            return None
        grade = EASE_NAMES.get(self.last.final, str(self.last.final))
        name = self._name(step.plugin_id)
        source = self.last.source
        text = (
            _LAST_CARD.format(grade=grade, name=name)
            if source is GradeSource.BUTTON
            else _LAST_CARD_FROM.format(grade=grade, name=name, source=source.label)
        )
        words = step.words()
        return {
            "text": tr(text) + (f" ({words})" if words else ""),
            "reason": tr(self.last_reason),
        }

    def _name(self, plugin_id: str) -> str:
        for status in self.statuses:
            if status.plugin_id == plugin_id:
                return status.name
        return self.names.get(plugin_id, plugin_id)
