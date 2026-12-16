"""What the Pronunciation check's model pickers offer, and where the re-check starts (no ``aqt``
import).

Both are the shared model control. The re-check picker offers the cloud speech-to-text
providers set up on this computer and the learner's own endpoints with the speech model each
serves; it starts on the learner's last pick in it, remembered with the settings
(:class:`~.recheck_choice.RecheckChoice`), and before any pick on the model that transcribed the
take. The sounds picker (Sounds mode) offers the learner's endpoints alone: only they serve a
model that hears sounds (kind ``phonemes``, ADR-101), each asked for its own. Anything the
provider hub cannot say leaves a picker working with less, never failing the panel.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.hub.views import ModelSources
from omnia.core.intelligence.providers.stt import CLOUD_STT_MODELS, STT_REGISTRY
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.feedback.recheck_choice import RecheckChoice

logger = get_logger("voice_answer")


class RecheckPicker:
    """The re-check picker's sources and its starting choice.

    Args:
        settings: Voice Answer's settings (the last pick, as it was stored).
        providers: Returns the plugin's provider hub.
        remember: Stores a pick, for the next panel and the next session.
    """

    def __init__(
        self,
        settings: VoiceAnswerSettings,
        providers: Callable[[], Any],
        remember: Callable[[RecheckChoice], None] = lambda _choice: None,
    ) -> None:
        self._settings = settings
        self._providers = providers
        self._remember = remember
        # A pick made since the settings were read (they are a snapshot).
        self._last: Optional[RecheckChoice] = None

    def payload(self, selected: Mapping[str, str]) -> dict[str, Any]:
        """The picker as the panel draws it, on ``selected`` (empty: the stored choice)."""
        sources = ModelSources(
            self._offered_engines(),
            self._endpoints(),
            endpoint_models=self._served_speech,
            kind="stt",
            remote_models=lambda name: CLOUD_STT_MODELS.get(name, ()),
        )
        if not selected:
            stored = self.stored_choice()
            selected = {
                "provider": stored.provider,
                "model": stored.model,
                "mode": stored.mode,
            }
        return {
            "sources": sources.payload(),
            "labels": sources.labels(),
            "selected": dict(selected),
        }

    def sounds(self, selected: RecheckChoice) -> dict[str, Any]:
        """The sounds model picker as the panel draws it, on ``selected``."""
        sources = ModelSources({}, self._endpoints(), kind="phonemes")
        return {
            "sources": sources.payload(),
            "labels": sources.labels(),
            "selected": {
                "provider": selected.provider,
                "model": selected.model,
                "mode": selected.mode,
            },
        }

    def stored_choice(self) -> RecheckChoice:
        """The last pick, else the model that transcribed the take (``RecheckChoice``)."""
        if self._last is not None:
            return self._last
        settings = self._settings
        return RecheckChoice.stored(
            settings.check_provider,
            settings.check_model,
            self._providers(),
            settings.check_mode,
        )

    def picked(self, choice: RecheckChoice) -> None:
        """The learner re-checked with ``choice`` in the picker: start on it next time."""
        if choice.provider and choice != self.stored_choice():
            self._last = choice
            self._remember(choice)

    def _offered_engines(self) -> Mapping[str, Any]:
        """The cloud speech-to-text providers the re-check offers (``ProviderOffer``)."""
        try:
            offered: Mapping[str, Any] = self._providers().offered("stt", STT_REGISTRY)
            return offered
        # Boundary: the picker still offers every provider, as before.
        except Exception:
            logger.exception("voice_answer: could not tell which engines are set up")
            return STT_REGISTRY

    def _endpoints(self) -> list[str]:
        """The user's own endpoints, offered beside the cloud providers (none when the hub
        cannot say)."""
        try:
            return list(self._providers().endpoints())
        # Boundary: the picker still offers the cloud providers.
        except Exception:
            logger.exception(
                "voice_answer: could not list the endpoints for the re-check"
            )
            return []

    def _served_speech(self, endpoint: str) -> list[str]:
        """The speech model an endpoint serves (chosen on its card), offered under it."""
        try:
            return list(self._providers().endpoint_models(endpoint, "stt"))
        # Boundary: without it the endpoint takes a typed model, as before.
        except Exception:
            logger.exception("voice_answer: could not read an endpoint's speech model")
            return []
