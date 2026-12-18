"""How each part of a stepped answer is asked: :class:`PartForms`.

Memory Stages decides how strongly a card is asked from its memory (choice while weak, a cue in
between, typing once secure) and offers that decision by name, while it is on. A
stepped answer asks every part in that form, part by part. Without Memory Stages on the card,
each part is said aloud (:data:`SAY`): graded when Voice Answer hears it, else left to the
learner.

With "Remember weak parts" on, the part the card scored lowest last time (under
:data:`~..scoring.part.OK_FROM`) is asked one form easier: type becomes a cue, a cue a choice.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from typing import Optional

CHOICE = "choice"
CUE = "cue"
TYPE = "type"
SAY = "say"
#: The forms Memory Stages decides, easiest first.
DECIDED = (CHOICE, CUE, TYPE)
#: One form easier than each.
EASIER = {TYPE: CUE, CUE: CHOICE, CHOICE: CHOICE, SAY: SAY}


class PartForms:
    """The form of every part of one showing."""

    @staticmethod
    def of(decided: str, count: int, weakest: Optional[int] = None) -> tuple[str, ...]:
        """Each of ``count`` parts asked in ``decided`` (:data:`SAY` when it names none), the
        ``weakest`` one form easier."""
        form = decided if decided in DECIDED else SAY
        forms = [form] * max(0, count)
        if weakest is not None and 0 <= weakest < len(forms):
            forms[weakest] = EASIER[form]
        return tuple(forms)
