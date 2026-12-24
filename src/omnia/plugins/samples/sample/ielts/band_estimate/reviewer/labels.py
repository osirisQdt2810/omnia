"""What the page shows for an estimate: :class:`BlockLabels`, in Omnia's language.

The page holds no words of its own: it draws the view it is handed. A view is ``{card_id,
state, title}`` with, when it has them, ``message`` (one line), ``button`` (its label: the
estimate can be asked for), ``notes`` and ``estimate`` (the bands and the faults).

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from typing import Any

from omnia.core.language.i18n import Text, tr
from omnia.plugins.samples.sample.ielts.band_estimate.estimating.criteria import (
    CriteriaSet,
)
from omnia.plugins.samples.sample.ielts.band_estimate.estimating.reply import (
    BandEstimate,
)

TITLE = Text(
    "AI estimate, not an official score",
    "Ước lượng của AI, không phải điểm chính thức",
)
ESTIMATE = Text("Estimate my band", "Ước lượng band")
#: The chip on a Speaking test's front while an answer is heard.
LISTENING = Text("Listening for your estimate", "Đang nghe để ước lượng")
WRITING_DOWN = Text(
    "Writing down your last answer…", "Đang chép lại câu trả lời cuối của bạn…"
)
RUNNING = Text("Estimating…", "Đang ước lượng…")
FAILED = Text("No estimate: {error}", "Không ước lượng được: {error}")
NEEDS_VOICE = Text(
    "Turn on Voice Answer for an estimate of a spoken test, then take it again.",
    "Hãy bật Voice Answer để ước lượng bài nói, rồi thi lại.",
)
HEARD = Text(
    "Heard {heard} of {asked} answers.", "Nghe được {heard}/{asked} câu trả lời."
)
LISTEN_ERROR = Text(
    "An answer could not be heard: {error}", "Có câu trả lời không nghe được: {error}"
)
OVERALL = Text("Overall", "Overall")
SOME_CRITERIA = Text("from {judged} of {all} criteria", "từ {judged}/{all} tiêu chí")
FAULTS = Text("What to fix first", "Cần sửa trước")
YOU_WROTE = Text("You wrote", "Bạn viết")
YOU_SAID = Text("You said", "Bạn nói")
BETTER = Text("Better", "Nên là")


class BlockLabels:
    """Builds the views of one card's block.

    Args:
        card_id: The card they are for; the page draws no other card's.
        spoken: Whether the answer was said rather than written.
        notes: What every view of it says besides (how much was heard, what failed).
    """

    def __init__(self, card_id: int, spoken: bool, notes: tuple[str, ...] = ()) -> None:
        self._card_id = card_id
        self._spoken = spoken
        self._notes = notes

    def refused(self, why: str) -> dict[str, Any]:
        """There is nothing to send: why, and no button."""
        return self._view("refused", message=tr(why))

    def pending(self) -> dict[str, Any]:
        """The last words of a spoken test are still being written down."""
        return self._view("pending", message=tr(WRITING_DOWN))

    def ready(self) -> dict[str, Any]:
        """The estimate can be asked for."""
        return self._view("ready", button=tr(ESTIMATE))

    def running(self) -> dict[str, Any]:
        """The model is judging."""
        return self._view("running", message=tr(RUNNING))

    def error(self, why: str) -> dict[str, Any]:
        """The request failed: why, and the button again."""
        return self._view(
            "error", message=tr(FAILED.format(error=why)), button=tr(ESTIMATE)
        )

    def done(
        self, estimate: BandEstimate, criteria: CriteriaSet, *notes: str
    ) -> dict[str, Any]:
        """The estimate, a line for each criterion, the ones not judged too."""
        found = estimate.payload()
        judged = len(criteria.judged())
        every = len(criteria.criteria)
        view = self._view("done")
        view["notes"] += [tr(note) for note in notes]
        view["estimate"] = {
            "overall": {
                "name": tr(OVERALL),
                "band": found["overall"],
                "note": (
                    ""
                    if judged == every
                    else tr(SOME_CRITERIA.format(judged=judged, all=every))
                ),
            },
            "criteria": [
                {
                    "name": tr(c.name),
                    "band": str(found["bands"].get(c.key, "")),
                    "reason": found["reasons"].get(c.key, ""),
                    "note": tr(c.unjudged or c.note),
                }
                for c in criteria.criteria
            ],
            "faults": found["faults"],
            "labels": {
                "faults": tr(FAULTS),
                "quote": tr(YOU_SAID if self._spoken else YOU_WROTE),
                "better": tr(BETTER),
            },
        }
        return view

    def _view(self, state: str, **parts: Any) -> dict[str, Any]:
        return {
            "card_id": self._card_id,
            "state": state,
            "title": tr(TITLE),
            "notes": [tr(note) for note in self._notes],
            **parts,
        }
