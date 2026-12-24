"""The card's own models and Bias recognition, as the Pronunciation check uses them (no ``aqt``).

A note type or a card may have its own speech and Scoring models (ADR-115), and its own Hint
strength. :class:`CheckCard` reads them through what the card's settings say
(:class:`~.levels.CardLevels`, Voice Answer's ``CardReader``): the speech model that hears the
take, the Scoring model that weighs it, and the take's level picker, heard and weighed level by
level. Without a card reader (a page with no cards) the shared speech model hears the take, no
Scoring model weighs it and there is no level picker.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.plugins.reviewing.voice_answer.feedback.fit.levels import (
    CardLevels,
    FitLevels,
    RunAsync,
)
from omnia.plugins.reviewing.voice_answer.feedback.fit.scoring import (
    FitAnswer,
    FitScoring,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition import (
    TranscriptScoring,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.fields import (
    BY_WORDS,
    SCORING_METHOD_LABELS,
)
from omnia.plugins.reviewing.voice_answer.matching.sounds import DEFAULT_RULE

logger = get_logger("voice_answer")


class CheckCard:
    """The card's own models and levels, for the check of its take.

    Args:
        cards: What the card's settings say (None: no card reader).
        providers: The plugin's provider hub.
        run_async: Runs a slow step off the Qt thread.
    """

    def __init__(
        self,
        cards: Callable[[], Optional[CardLevels]],
        providers: Callable[[], Any],
        run_async: RunAsync,
    ) -> None:
        self._cards = cards
        self._providers = providers
        self._run_async = run_async

    def speech_pin(self, card: Any) -> dict[str, str]:
        """``card``'s own speech model as the provider hub's pin (``{}``: Voice Answer's)."""
        cards = self._cards()
        return cards.speech_pin(card) if cards is not None and card is not None else {}

    def pin_of(self, current: Callable[[], Any]) -> Callable[[], dict[str, str]]:
        """The pin of the card ``current`` returns, read each time (the re-check picker starts
        on the model that heard the take)."""
        return lambda: self.speech_pin(current())

    def speech(self, card: Any) -> Any:
        """The speech model ``card`` is heard with: its own, else Voice Answer's (raises what
        building it raises)."""
        return self._providers().stt(**self.speech_pin(card))

    def scorer(self, card: Any) -> Optional[TranscriptScoring]:
        """``card``'s Scoring model: its own, else the shared one (None: none chosen)."""
        cards = self._cards()
        if cards is None or card is None:
            return None
        return cards.aids(card).scorer

    def fit(self, card: Any, audio: bytes) -> FitScoring:
        """A take's fit, weighed by ``card``'s Scoring model, its Scoring method named."""
        cards = self._cards()
        return FitScoring(
            self.scorer(card),
            self._run_async,
            audio,
            self.method(card),
            DEFAULT_RULE if cards is None or card is None else cards.sound_rule(card),
        )

    def method(self, card: Any) -> str:
        """``card``'s Scoring method as the block names it (``""``: no card to read)."""
        cards = self._cards()
        if cards is None or card is None:
            return ""
        method = cards.scoring_method(card)
        return SCORING_METHOD_LABELS.get(method, SCORING_METHOD_LABELS[BY_WORDS])

    def levels(
        self, card: Any, audio: bytes, language: str, picked: str = ""
    ) -> Optional[FitLevels]:
        """The take's level picker, from ``card``'s settings as they read now, on ``picked``
        (``""``: the card's own level); None with no card to read."""
        cards = self._cards()
        if cards is None or card is None:
            return None
        try:
            model = str(self.speech(card).model or "")
        # Boundary: a speech model that cannot be built greys nothing; hearing says why.
        except Exception:
            logger.exception(
                "voice_answer: could not read the speech model for the levels"
            )
            model = ""
        return FitLevels.read(
            cards,
            card,
            model,
            selected=picked,
            run_async=self._run_async,
            audio=audio,
            language=language,
        )

    def hear(
        self,
        levels: FitLevels,
        fit: Optional[FitScoring],
        answer: FitAnswer,
        card: Any,
        on_change: Callable[[], None],
    ) -> None:
        """Hear the take at the picked level (once, off the Qt thread), then weigh what it
        heard (once per transcript); ``on_change`` each time something came."""
        cards = self._cards()
        if cards is None:
            return
        level = levels.selected

        def heard() -> None:
            self.weigh(levels, fit, answer, on_change)
            on_change()

        levels.hear(lambda: cards.hint(card, level), lambda: self.speech(card), heard)
        self.weigh(levels, fit, answer, on_change)

    @staticmethod
    def weigh(
        levels: FitLevels,
        fit: Optional[FitScoring],
        answer: FitAnswer,
        on_change: Callable[[], None],
    ) -> None:
        """Weigh what the picked level heard, unless it was (or nothing was heard yet); only
        the Acoustic check is weighed, every other level shows what it heard."""
        if fit is not None and levels.weighs and levels.text():
            fit.weigh(answer, levels.text(), on_change)
