"""Pure grading of a score a card template reports (no Anki imports).

A template that runs its own interactive check — a multiple choice, a fill-in, a "which of
these is a synonym" — knows whether the learner got it right; Anki does not. The template says
so over the bridge::

    pycmd("omnia:word_mastery:score:<correct>:<total>:<elapsed_ms>[:<card_id>]")

where ``card_id`` is ``window.omniaMastery.card_id``; a report naming another card is refused.

and the grade is read off that report instead of the button press, including the Good that Auto
Flip presses on a timer. That is the difference between FSRS learning how often a card was shown
and learning whether it was recalled.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Optional

EASE_AGAIN = 1
EASE_HARD = 2
EASE_GOOD = 3

#: An answer slower than this is a struggle, even when it is right. A minute, not seconds: a
#: template's quiz can ask several blanks, some with several right answers to tick, and its clock
#: runs from the moment the card appears, audio included.
DEFAULT_SLOW_MS = 60_000


@dataclass(frozen=True)
class TemplateScore:
    """One interactive result, as the template reported it.

    Attributes:
        correct: Items answered right (``0 <= correct <= total``).
        total: Items asked (``>= 1``).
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
        "card_id": 1234}``); ``elapsed_ms`` and ``card_id`` are optional. Anything else — a
        non-number, a negative, more right than asked, nothing asked — is refused: the report
        comes from template code a user wrote, and a wrong grade teaches FSRS something false.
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
        if total < 1 or not 0 <= correct <= total or elapsed < 0:
            return None
        return cls(correct, total, elapsed, card_id)


@dataclass(frozen=True)
class ScoreGrader:
    """Maps a :class:`TemplateScore` to an ease.

    * everything right → Good — or Hard when it took longer than ``slow_ms``;
    * some right → Hard;
    * nothing right → Again.

    Never Easy: a template's check is a recognition test at best, and Easy would claim more
    than it measured.
    """

    slow_ms: int = DEFAULT_SLOW_MS

    def ease_for(self, score: TemplateScore) -> int:
        """The ease for ``score``."""
        if score.correct == 0:
            return EASE_AGAIN
        if score.correct < score.total:
            return EASE_HARD
        if self.slow_ms > 0 and score.elapsed_ms > self.slow_ms:
            return EASE_HARD
        return EASE_GOOD
