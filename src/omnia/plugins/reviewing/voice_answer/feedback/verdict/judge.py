"""Whether a spoken answer was right, as the spoken verdict says it (:class:`VerdictJudge`).

Voice Answer's own check decides; this only reads its one judgement of the card on screen
(:class:`~omnia.plugins.reviewing.voice_answer.matching.judging.Judgement`), the same the grade
reads, so the clip and the grade never disagree:

* **No answer**: a take that heard nothing (a hands-free listen that timed out);
* **Correct**: what was heard is the answer word for word (after the acoustic check's
  correction; a compound written apart or joined is the same answer), or the matching
  strategy found the answer itself, or every key phrase (a long answer without them: the
  answer itself, taken whole) was said;
* **Incorrect**: anything else that was checked, and a guess.

A card not answered by voice and a language the check cannot split into words get no verdict:
nothing is said.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from typing import Any, Optional

from omnia.plugins.reviewing.voice_answer.matching.judging import (
    CORRECT,
    INCORRECT,
    NO_ANSWER,
    Judgement,
)

#: Every verdict, in the order the clips are listed.
VERDICTS = (CORRECT, INCORRECT, NO_ANSWER)

__all__ = ["CORRECT", "INCORRECT", "NO_ANSWER", "VERDICTS", "VerdictJudge"]


class VerdictJudge:
    """Reads a card's spoken-answer result as one of :data:`VERDICTS`, or None."""

    def judge(self, result: Any) -> Optional[str]:
        """The verdict on ``result`` (a ``VoiceResult``, or None when the card has none)."""
        if result is None:
            return None
        if not str(result.transcript or "").strip():
            return NO_ANSWER
        return Judgement.of(result.report).verdict
