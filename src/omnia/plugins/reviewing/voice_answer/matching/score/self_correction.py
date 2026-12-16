"""What a self-corrected answer pays (pure).

The matching strategy says when an answer was found after wrong tries or a restart
(``SELF_CORRECTED``). It pays the self-correction penalty (25% by default), once or once per
wrong try ("Per extra try", ``1 − (1 − p)ⁿ``). Per key phrase (the default), the penalty hits the
corrected phrase's share only, and the total never passes the set penalty: on a card with three
key phrases, one corrected phrase costs 25% ÷ 3 ≈ 8%; on a one-phrase card, 25% however many
tries. Off, the whole score pays it, per extra try included (as before the spoken score).

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from typing import Optional

from omnia.core.language.i18n import Text
from omnia.core.reviewer.ease_pipeline import AnswerPenalties
from omnia.plugins.reviewing.voice_answer.matching.strategies import (
    SELF_CORRECTED,
    MatchResult,
)

#: A full answer found after one wrong try scores 100% × (1 − 0.25) = 75%, in the Hard band.
SELF_CORRECTION_PENALTY = 0.25
#: What a self-correction is called where a score shows its deductions.
SELF_CORRECTION = Text("self-correction", "tự sửa")


class SelfCorrectionFactor:
    """The self-correction penalty.

    Args:
        penalty: What a self-correction pays, 0..1.
        per_try: Whether it is paid once per wrong try, else once.
        per_phrase: Whether it hits the corrected phrase's share only, else the whole score.
    """

    def __init__(
        self,
        penalty: float = SELF_CORRECTION_PENALTY,
        *,
        per_try: bool = False,
        per_phrase: bool = True,
    ) -> None:
        self._penalty = max(0.0, min(1.0, penalty))
        self._per_try = per_try
        self._per_phrase = per_phrase

    def for_repairs(self, repairs: int) -> float:
        """What one self-corrected phrase with ``repairs`` wrong tries pays (0..1)."""
        tries = max(repairs, 1) if self._per_try else 1
        return AnswerPenalties.combined([self._penalty] * tries)

    def penalty(self, attempt: Optional[MatchResult], phrases: int) -> float:
        """What the answer pays for ``attempt`` on a card with ``phrases`` key phrases."""
        if attempt is None or attempt.verdict != SELF_CORRECTED:
            return 0.0
        paid = self.for_repairs(attempt.repairs)
        if not self._per_phrase:
            return paid
        return min(self._penalty, paid / max(phrases, 1))
