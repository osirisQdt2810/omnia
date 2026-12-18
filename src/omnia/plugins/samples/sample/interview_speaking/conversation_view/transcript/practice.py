"""One answered step of "Practise the whole conversation": :class:`PracticeTurn`.

The interviewer asks the steps in order; Voice Answer listens to each answer, and its key-phrase
check says which of the step's key phrases were said (or, with Voice Answer off, the learner
ticks them). A step is SLOW when speech started more than :data:`SLOW_START_MS` after the
question appeared: in an interview that pause is what the interviewer notices first. The end
summary lists, per step, the key phrases missed and the slow starts. Nothing is graded and no
card's schedule changes.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from omnia.core.language.i18n import Text, tr

#: Speech starting later than this after the question counts as a slow start (milliseconds).
SLOW_START_MS = 5_000

_COVERED = Text("{covered} of {total} key phrases", "{covered}/{total} cụm từ khóa")
_NO_PHRASES = Text("No key phrases to check.", "Không có cụm từ khóa để kiểm tra.")
_SLOW = Text("slow start: {seconds} s", "bắt đầu chậm: {seconds} giây")


@dataclass(frozen=True)
class PracticeTurn:
    """What one practised step came to.

    Attributes:
        covered: The step's key phrases that were said, in the note's order.
        missed: The ones that were not.
        start_ms: How long after the question speech started (``0``: unknown).
    """

    covered: tuple[str, ...] = ()
    missed: tuple[str, ...] = ()
    start_ms: int = 0

    @classmethod
    def checked(
        cls, phrases: Iterable[Mapping[str, Any]], start_ms: int
    ) -> PracticeTurn:
        """From a key-phrase check's phrases (``[{phrase, covered}]``, Voice Answer's)."""
        found = [p for p in phrases if isinstance(p, Mapping) and p.get("phrase")]
        return cls(
            covered=tuple(str(p["phrase"]) for p in found if p.get("covered")),
            missed=tuple(str(p["phrase"]) for p in found if not p.get("covered")),
            start_ms=max(0, int(start_ms)),
        )

    @classmethod
    def ticked(
        cls, key_phrases: Sequence[str], ticks: Iterable[str], start_ms: int
    ) -> PracticeTurn:
        """From the learner's own ticks (Voice Answer off): a tick is a phrase said."""
        said = set(ticks)
        return cls(
            covered=tuple(p for p in key_phrases if p in said),
            missed=tuple(p for p in key_phrases if p not in said),
            start_ms=max(0, int(start_ms)),
        )

    @property
    def slow(self) -> bool:
        """Speech started late (:data:`SLOW_START_MS`)."""
        return self.start_ms > SLOW_START_MS

    def payload(self) -> dict[str, Any]:
        """The step's result as the panel shows it, and keeps for the end summary."""
        total = len(self.covered) + len(self.missed)
        said = (
            tr(_COVERED.format(covered=len(self.covered), total=total))
            if total
            else tr(_NO_PHRASES)
        )
        return {
            "covered": list(self.covered),
            "missed": list(self.missed),
            "slow": self.slow,
            "said": said,
            "slowWords": (
                tr(_SLOW.format(seconds=round(self.start_ms / 1000)))
                if self.slow
                else ""
            ),
        }
