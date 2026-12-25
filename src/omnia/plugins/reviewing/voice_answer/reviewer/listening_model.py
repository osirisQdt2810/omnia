"""The model hands-free listening tells speech from noise with (How noise is handled: AI).

The plugin's :class:`~omnia.core.intelligence.speech.listening.activity.SpeechSource`: each
listen gets the voice-activity model its settings name, or Omnia's default, and one that had to do
without it leaves a line for the answer's panel (ADR-149).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from omnia.core.language.i18n import t

if TYPE_CHECKING:
    from omnia.core.intelligence.providers.stt.voice_activity import SpeechDetector
    from omnia.core.intelligence.speech.listening.endpointing import NoiseHandling


class ListeningModel:
    """Hands each listen its voice-activity model, and keeps why the last one did without.

    Args:
        providers: The provider hub, read per listen, so a changed choice applies to the next.
    """

    def __init__(self, providers: Callable[[], Any]) -> None:
        self._providers = providers
        self._why = ""

    @staticmethod
    def open_downloads(repo: Any, parent: Any = None) -> None:
        """AI settings on 🔑 Keys: a voice-activity model is downloaded on an endpoint's card."""
        from omnia.gui.intelligence.settings.dialog import open_ai_settings

        open_ai_settings(repo, parent, tab="keys")

    def detector(self, noise: NoiseHandling) -> SpeechDetector:
        self._why = ""
        detector: SpeechDetector = self._providers().speech_detector(
            noise.vad_provider, noise.vad_model, noise.vad_mode
        )
        return detector

    def fell_back(self, reason: str) -> None:
        self._why = reason

    def take_note(self) -> str:
        """The panel's line for the answer just heard (``""``: the model listened, or none was
        asked for); then forgotten."""
        why, self._why = self._why, ""
        if not why:
            return ""
        return t(
            "The AI could not tell speech from noise this time, so Omnia listened as Robust: "
            "{why}.",
            "Lần này AI không phân biệt được lời nói với tiếng ồn, nên Omnia đã nghe như Chống "
            "ồn: {why}.",
            why=why,
        )
