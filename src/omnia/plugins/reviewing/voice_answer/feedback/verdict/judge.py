"""Whether a spoken answer was right, as the spoken verdict says it (:class:`VerdictJudge`).

Voice Answer's own check decides; this only reads its result for the card on screen:

* **No answer**: a take that heard nothing (a hands-free listen that timed out);
* **Correct**: on a card with key phrases, every key phrase reached its threshold; on a short
  answer (one word, phrase or sentence the matching strategy checks), what was heard, after the
  acoustic check's correction, is the answer word for word once case and punctuation are dropped
  (another form of the word, "pounced" for "pounce", is not; a compound written apart or joined,
  "nail brush" for "nailbrush", is the same answer);
* **Incorrect**: anything else that was checked.

A card not answered by voice, a long answer without key phrases (never graded) and a language
the check cannot split into words get no verdict: nothing is said.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any, Optional

CORRECT = "correct"
INCORRECT = "incorrect"
NO_ANSWER = "no_answer"
#: Every verdict, in the order the clips are listed.
VERDICTS = (CORRECT, INCORRECT, NO_ANSWER)

#: A word in any script; an inner apostrophe keeps a contraction one word.
_WORD = re.compile(r"[^\W_]+(?:['’][^\W_]+)?")


class VerdictJudge:
    """Reads a card's spoken-answer result as one of :data:`VERDICTS`, or None."""

    def judge(self, result: Any) -> Optional[str]:
        """The verdict on ``result`` (a ``VoiceResult``, or None when the card has none)."""
        if result is None:
            return None
        if not str(result.transcript or "").strip():
            return NO_ANSWER
        report = result.report
        if report is None or report.unsupported:
            return None
        if report.phrases:
            return CORRECT if all(p.covered for p in report.phrases) else INCORRECT
        if report.attempt is None:
            return None
        return CORRECT if self._said_exactly(result) else INCORRECT

    def _said_exactly(self, result: Any) -> bool:
        """Whether what was heard is the answer, or one line of it, word for word."""
        attempt = result.report.attempt
        heard = self.words(attempt.said or result.transcript)
        if not attempt.accepted or not heard:
            return False
        text = str(getattr(result.answer, "text", "") or "")
        return any(
            self.same_words(heard, self.words(answer))
            for answer in (text, *text.splitlines())
        )

    @staticmethod
    def same_words(heard: list[str], answer: list[str]) -> bool:
        """The same words, or the same letters split differently: "nail brush" said for
        "nailbrush", "ice cream" for "ice-cream" (a speech model writes compounds either way).
        """
        return heard == answer or (bool(answer) and "".join(heard) == "".join(answer))

    @staticmethod
    def words(text: str) -> list[str]:
        """``text``'s words, case-folded, punctuation dropped (no stemming)."""
        return _WORD.findall(unicodedata.normalize("NFC", text).casefold())
