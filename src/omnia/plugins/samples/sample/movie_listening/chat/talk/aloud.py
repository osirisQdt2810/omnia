"""The partner's answers read aloud (:class:`ReplyVoice`)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.presets import AIChoice
from omnia.core.intelligence.speech.word_sound import Voice
from omnia.core.system import anki_compat

logger = get_logger("scene_chat")


class ReplyVoice:
    """Speaks one answer at a time; a newer one, or :meth:`stop`, takes its place.

    Args:
        providers: Omnia's providers, read for each answer.
    """

    def __init__(self, providers: Callable[[], Any]) -> None:
        self._providers = providers
        self._turn = 0
        self._played = False

    def say(self, text: str, own: AIChoice) -> None:
        """Speak ``text``, in English, off the main thread, then play it."""
        self.stop()
        if not text:
            return
        turn = self._turn
        hub = self._providers()
        voice = Voice.of(hub, "en", hub.tts_speed(), own)

        def play(spoken: tuple[bytes, str]) -> None:
            if turn != self._turn:
                return
            self._played = True
            anki_compat.play_audio(*spoken)

        anki_compat.run_in_background(
            lambda: voice.speak(hub, text),
            on_success=play,
            # The answer is there to read: said in the log, no more.
            on_failure=lambda exc: logger.warning(
                "scene_chat: an answer could not be read aloud: %s", exc
            ),
            uses_collection=False,
        )

    def stop(self) -> None:
        """Say nothing more: neither what is being made nor what is being played."""
        self._turn += 1
        if self._played:
            anki_compat.stop_card_audio()
        self._played = False
