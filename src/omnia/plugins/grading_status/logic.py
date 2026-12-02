"""Pure logic of the grading-status label (no Anki imports — unit-testable).

The label answers one question the learner kept asking: *which of my plugins is changing this
card's grade, and to what?* Everything it says comes from the ease pipeline — the graders'
own descriptions (:class:`~omnia.core.reviewer.ease_pipeline.GraderStatus`), a preview fold on
the answer side and the trace of the last real answer — so this module only decides how to
SAY it. :class:`GradingReport` turns those into the JSON payload the reviewer JS draws.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Any, Optional

from omnia.core.reviewer.ease_pipeline import EASE_NAMES, EaseDecision, GraderStatus

#: Where the label may sit, in the card area's corners. The first is the default.
POSITIONS = ("top_right", "top_left", "bottom_right", "bottom_left")
DEFAULT_POSITION = POSITIONS[0]

QUESTION = "question"
ANSWER = "answer"

_NOTHING_APPLIES = "your press stands"
_NO_GRADERS = (
    "No grading feature is on, so nothing changes your grade: "
    "the button you press stands."
)
_STEPS_ASIDE = (
    "A measured grade decides this card; this rule only caps grades nothing measured."
)


def normalize_position(value: Any) -> str:
    """``value`` when it names a corner, else the default.

    Translated, never rejected: the setting is synced, and a value written by a newer build (or
    by hand) must still put the label somewhere (ADR-024).
    """
    return value if value in POSITIONS else DEFAULT_POSITION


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
    """

    side: str
    statuses: tuple[GraderStatus, ...]
    names: Mapping[str, str] = field(default_factory=dict)
    preview: Optional[EaseDecision] = None
    last: Optional[EaseDecision] = None
    last_reason: str = ""

    def payload(self, *, position: Any, compact: bool) -> dict[str, Any]:
        """The JSON-ready object the reviewer script renders."""
        return {
            "position": normalize_position(position),
            "compact": bool(compact),
            "side": self.side,
            "headline": self.headline(),
            "title": (
                "This card will be graded"
                if self.side == ANSWER
                else "Grading on this card"
            ),
            "graders": [
                {
                    "name": s.name,
                    "state": s.state,
                    "reason": s.reason,
                    "applies": s.applies,
                }
                for s in self.shown_statuses()
            ],
            "note": "" if self.statuses else _NO_GRADERS,
            "last": self.last_line(),
        }

    def is_empty(self) -> bool:
        """Nothing to say: no grader is on and no previous card to report, so no label."""
        return not self.statuses and self.last_line() is None

    def headline(self) -> str:
        """The pill's text: who acts on the question side, the outcome on the answer side."""
        if self.side == ANSWER:
            return self.verdict()
        labels = [s.label for s in self.statuses if s.applies]
        return " · ".join(labels) if labels else _NOTHING_APPLIES

    def verdict(self) -> str:
        """``"→ Hard by Overdue Guard"``: the grade this card is about to get, and from whom."""
        if self.preview is None:
            return _NOTHING_APPLIES
        grade = EASE_NAMES.get(self.preview.final, str(self.preview.final))
        step = self.preview.decided_by
        if step is not None:
            return f"→ {grade} by {self._name(step.plugin_id)}"
        presser = self.presser()
        if presser is not None:
            return f"→ {grade} by {presser.name}"
        return f"→ {_NOTHING_APPLIES}"

    def presser(self) -> Optional[GraderStatus]:
        """The active grader that presses a button for the learner (Auto Flip), if any."""
        return self.presser_of(self.statuses)

    @staticmethod
    def presser_of(statuses: Sequence[GraderStatus]) -> Optional[GraderStatus]:
        """The first of ``statuses`` that applies and presses a button for the learner."""
        return next((s for s in statuses if s.applies and s.presses is not None), None)

    def shown_statuses(self) -> list[GraderStatus]:
        """The statuses as listed: a rule the preview skipped for a measurement says so."""
        yielded = set(self.preview.yielded) if self.preview is not None else set()
        return [
            (
                replace(s, state="steps aside", reason=_STEPS_ASIDE, applies=False)
                if s.plugin_id in yielded
                else s
            )
            for s in self.statuses
        ]

    def last_line(self) -> Optional[dict[str, str]]:
        """``{"text", "reason"}`` for the previous card, when a grader decided its grade."""
        if self.side != QUESTION or self.last is None:
            return None
        step = self.last.decided_by
        if step is None:
            return None
        grade = EASE_NAMES.get(self.last.final, str(self.last.final))
        return {
            "text": f"Last card: {grade} by {self._name(step.plugin_id)}",
            "reason": self.last_reason,
        }

    def _name(self, plugin_id: str) -> str:
        for status in self.statuses:
            if status.plugin_id == plugin_id:
                return status.name
        return self.names.get(plugin_id, plugin_id)
