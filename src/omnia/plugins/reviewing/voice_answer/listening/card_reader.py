"""What the card on screen expects of a spoken answer (no ``aqt`` import; see the bridge).

:class:`CardReader` reads a card through the reviewer bridge and Voice Answer's settings: the
model answer and key phrases it is compared with, the text its typing box expects, whether
Voice Answer runs on it and in which language, whether it listens hands-free, what it does once
an answer is written down (and when nothing is heard), how its answer is matched, whether Voice
Answer grades it, and the prompt the speech model is sent before it hears an answer. The controller and its hands-free extension ask it; the plugin asks
it through the controller (:attr:`~.controller.VoiceController.card`).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace
from typing import TYPE_CHECKING, Any

from omnia.core.components.logs import get_logger
from omnia.plugins.reviewing.voice_answer.cards.after_transcribing import (
    AfterTranscribing,
)
from omnia.plugins.reviewing.voice_answer.cards.match_setup import MatchSetup
from omnia.plugins.reviewing.voice_answer.listening.recognition.hint import (
    RecognitionHint,
)
from omnia.plugins.reviewing.voice_answer.matching.answer_source import (
    ModelAnswerResolver,
)
from omnia.plugins.reviewing.voice_answer.matching.reference import ModelAnswer

if TYPE_CHECKING:
    from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
    from omnia.plugins.reviewing.voice_answer.reviewer.bridge import ReviewerBridge

logger = get_logger("voice_answer")


class CardReader:
    """What a card expects of a spoken answer, for one settings snapshot.

    Args:
        settings: Voice Answer's settings.
        bridge: Reads the card's note, templates and typing box.
    """

    def __init__(self, settings: VoiceAnswerSettings, bridge: ReviewerBridge) -> None:
        self._settings = settings
        self._bridge = bridge
        self._resolver = ModelAnswerResolver(settings)

    def model_answer(self, card: Any) -> ModelAnswer:
        """What a spoken answer to ``card`` is compared with (empty when it cannot be read)."""
        try:
            return self._resolver.answer(self._bridge.card_view(card))
        # Boundary: a note that cannot be read still shows what was said.
        except Exception:
            logger.exception("voice_answer: could not read the note's answer fields")
            return ModelAnswer()

    def expected(self, card: Any) -> str:
        """The answer ``card`` expects as text: its typing box's field, or the model answer."""
        if card is None:
            return ""
        if self._bridge.has_typing_box(card):
            return self._bridge.typed_answer(card)
        return self.model_answer(card).text

    def box_answer(self, card: Any) -> ModelAnswer:
        """What a take typed into the box is checked against: the box's expected text, with
        the card's key phrases and stemming (at a Memory Stages choice the hidden box expects
        the correct option; the key phrases are still the card's own field)."""
        return replace(self.model_answer(card), text=self._bridge.typed_answer(card))

    def runs_on(self, card: Any) -> bool:
        """Whether Voice Answer answers ``card`` (a ticked card, or any on an unset note type)."""
        return self._resolver.runs_on(*self._where(card))

    def language(self, card: Any) -> str:
        """The language answers on ``card`` are given in (``""``: let the provider detect)."""
        return self._resolver.language_for(*self._where(card))

    def hands_free(self, card: Any) -> bool:
        """Whether ``card`` is answered hands-free (Auto mode, for its card's setup)."""
        return self._resolver.hands_free(*self._where(card))

    def after(self, card: Any) -> AfterTranscribing:
        """What ``card`` does once its answer is written down, and when nothing is heard."""
        return AfterTranscribing.of(self._settings, self._setup(card))

    def match_setup(self, card: Any) -> MatchSetup:
        """How ``card``'s answer is matched and what a repair costs (its own, or global)."""
        return MatchSetup.of(self._settings, self._setup(card))

    def grades(self, card: Any, answer: ModelAnswer) -> bool:
        """Whether Voice Answer measures an answer to ``card`` checked against ``answer``:
        "Grade spoken answers" on, key phrases to grade by, and the card's "Voice Answer
        grades this note type" on (the default)."""
        grades = self._setup(card).get("grades")
        return bool(
            self._settings.grade_from_coverage
            and answer.key_phrases
            and (grades if isinstance(grades, bool) else True)
        )

    def hint(self, card: Any) -> RecognitionHint:
        """What the speech model is told before it hears an answer to ``card``, by the
        Recognition settings (empty when the note cannot be read)."""
        if card is None:
            return RecognitionHint()
        try:
            return RecognitionHint.for_card(
                self._settings,
                self.expected(card),
                self._bridge.note_fields(card),
                self.language(card),
            )
        # Boundary: a note that cannot be read is transcribed without a hint.
        except Exception:
            logger.exception("voice_answer: could not read the note for the hint")
            return RecognitionHint()

    def _setup(self, card: Any) -> Mapping[str, Any]:
        """``card``'s own setup as stored (``{}`` without one)."""
        return self._resolver.setup_for(*self._where(card))

    def _where(self, card: Any) -> tuple[str, str]:
        """``card``'s note type and card template, as its setup is keyed."""
        return self._bridge.note_type(card), self._bridge.template_name(card)
