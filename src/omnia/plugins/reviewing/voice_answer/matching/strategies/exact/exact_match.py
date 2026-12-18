"""The strategy that tolerates nothing: today's behaviour, kept selectable (pure).

The target counts only when the cleaned transcript IS the target, word for word. Anything else
is :data:`~..contract.FAIL`, which leaves the grade to the key-phrase coverage as it was before
the tolerant strategy existed: no self-correction, no near-miss, no anti-guessing. (An answer
said exactly grades as fully covered.)

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from omnia.core.language.i18n import Text
from omnia.plugins.reviewing.voice_answer.matching.strategies.contract import (
    FAIL,
    FLUENT,
    REASON_NOT_SAID,
    REASON_SAID,
    MatchRequest,
    MatchResult,
    MatchStrategy,
)
from omnia.plugins.reviewing.voice_answer.matching.strategies.registry import (
    register_strategy,
)


@register_strategy
class ExactMatch(MatchStrategy):
    """Said exactly, or not said."""

    id = "exact"
    label = Text("Exact", "Chính xác")
    help = Text(
        "Only the answer said exactly as written counts; no hesitation is forgiven",
        "Chỉ tính khi nói đúng y như đáp án; không bỏ qua chỗ ngập ngừng nào",
    )

    def match(self, request: MatchRequest) -> MatchResult:
        """:data:`FLUENT` when the transcript is the target, else :data:`FAIL`."""
        heard = request.transcript_tokens
        if heard and heard == request.target:
            return MatchResult(
                FLUENT,
                1.0,
                1.0,
                1,
                (0, len(heard)),
                REASON_SAID,
                self.id,
                tuple(range(len(heard))),
            )
        return MatchResult(FAIL, reason=REASON_NOT_SAID, strategy=self.id)
