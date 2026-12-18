"""The default strategy: hesitation-tolerant, with an anti-guessing check (pure).

A beginner who says "X1, X2, X" or restarts a sentence did recall the answer, a little less
surely than one who said it at once. :class:`TolerantMatch` hands the request to the matcher
for its kind — :class:`~..word.WordScan` for one word, :class:`~..phrase.PhraseAlignment` for a
phrase or sentence — which both score words with the same :class:`~...tokens.TokenScorer`
(spelling and sound, so an ASR near-miss still counts).

Then it guards against guessing: when the answer was accepted but a COMPETING answer (another
option of a quiz, the antonym next to the synonym) is found in the transcript as well, the
learner listed answers rather than knew one, and the verdict is
:data:`~..strategy.AMBIGUOUS`.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Optional

from omnia.core.language.i18n import Text
from omnia.plugins.reviewing.voice_answer.matching.strategies.phrase import (
    PhraseAlignment,
)
from omnia.plugins.reviewing.voice_answer.matching.strategies.registry import (
    register_strategy,
)
from omnia.plugins.reviewing.voice_answer.matching.strategies.strategy import (
    AMBIGUOUS,
    PHRASE,
    REASON_COMPETITOR,
    WORD,
    MatchRequest,
    MatchResult,
    MatchStrategy,
    TargetMatcher,
)
from omnia.plugins.reviewing.voice_answer.matching.strategies.word import WordScan
from omnia.plugins.reviewing.voice_answer.matching.tokens import TokenScorer


@register_strategy
class TolerantMatch(MatchStrategy):
    """Wrong tries, false starts and near-misses forgiven; guessing is not."""

    id = "tolerant"
    label = Text("Tolerant", "Dễ tính")
    help = Text(
        "Hesitation, wrong tries and restarts are forgiven; a corrected answer grades lower",
        "Bỏ qua ngập ngừng, lần thử sai và nói lại; câu trả lời tự sửa được chấm thấp hơn",
    )

    def __init__(self, scorer: Optional[TokenScorer] = None) -> None:
        super().__init__(scorer)
        self._matchers: dict[str, TargetMatcher] = {
            WORD: WordScan(self.scorer, self.id),
            PHRASE: PhraseAlignment(self.scorer, self.id),
        }

    def match(self, request: MatchRequest) -> MatchResult:
        """The kind's verdict, made :data:`AMBIGUOUS` when a competitor was said too."""
        result = self._matchers[request.kind].match(request)
        if result.accepted and self._competitor_said(request):
            return replace(result, verdict=AMBIGUOUS, reason=REASON_COMPETITOR)
        return result

    def _competitor_said(self, request: MatchRequest) -> bool:
        for competitor in request.competitors:
            if not competitor or competitor == request.target:
                continue
            kind = WORD if len(competitor) == 1 else PHRASE
            rival = replace(request, target=competitor, kind=kind, competitors=())
            if self._matchers[kind].match(rival).accepted:
                return True
        return False
