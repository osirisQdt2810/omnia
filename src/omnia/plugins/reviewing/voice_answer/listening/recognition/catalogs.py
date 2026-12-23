"""The speech endpoints' catalogs, read once as Voice Answer turns on (TODO 71, pure).

With no Scoring model chosen and By words, a take is scored by its own speech model when that
model's endpoint is known to score (:meth:`~.aids.HintAids.scoring_by_default`). Known means its
omnia-infer catalog was read this Anki session, which used to happen only when a model picker
was drawn: after a restart every take said "no Scoring model". :class:`SpeechCatalogs` reads,
once and off the Qt thread, the catalog of each endpoint a note type, a card or Voice Answer
itself hears with where scoring by default may apply. A catalog that cannot be read (the
endpoint is down, or is no omnia-infer) is logged and stays unknown, as before.

Pure: no ``aqt``/``anki`` imports; the background runner is handed in.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import Any

from omnia.core.components.logs import get_logger
from omnia.plugins.reviewing.voice_answer.listening.recognition.aids import HintAids

logger = get_logger("voice_answer")


class SpeechCatalogs:
    """Reads the catalogs of the endpoints Voice Answer's speech models are on.

    Args:
        providers: The provider hub (asked on the main thread; one without ``read_catalog``
            reads nothing).
        bridge: Runs work off the main thread (``run_in_background``).
    """

    def __init__(self, providers: Callable[[], Any], bridge: Any) -> None:
        self._providers = providers
        self._bridge = bridge

    def read(self, aids: HintAids, scopes: Iterable[Any]) -> None:
        """Read, in the background, the catalog of each endpoint ``scopes`` (every note type's
        and card's settings, and the global ones) hear with where no Scoring model is chosen
        and the method is By words."""
        endpoints = sorted(
            {
                aids.speech(scope.speech_choice()).provider
                for scope in scopes
                if self._scores_by_default(scope)
            }
            - {""}
        )
        read = getattr(self._providers(), "read_catalog", None)
        if not endpoints or not callable(read):
            return
        self._bridge.run_in_background(
            lambda: [read(endpoint) for endpoint in endpoints],
            lambda _done: None,
            self._failed,
        )

    @staticmethod
    def _scores_by_default(scope: Any) -> bool:
        """Whether a take ``scope`` hears may be scored by its own speech model."""
        chosen = scope.scoring_choice()
        return not (chosen.provider and chosen.model) and not scope.by_sounds

    @staticmethod
    def _failed(exc: Exception) -> None:
        logger.info(
            "voice_answer: the speech endpoints' catalogs were not read: %s", exc
        )
