"""Puts the canned microphone and providers in place, and takes them away (:class:`CannedServices`).

The microphone is replaced once, on the module Voice Answer binds it on (the seam its own tests
use): every take after that records silence. The providers are registered and routed only for
the length of a reviewer shot: each active feature's text and speech-to-text choices point at
:data:`~.providers.CANNED`, and Omnia's text-to-speech default too. Afterwards the choices go
back to Omnia's default and the names leave the registries, because the settings pages list
every registered provider and a pane shot must show only the real ones.
"""

from __future__ import annotations

from typing import Any

from omnia.core.providers.llm.registry import LLM_REGISTRY, register_llm
from omnia.core.providers.presets import AIChoice
from omnia.core.providers.stt.registry import STT_REGISTRY, register_stt
from omnia.core.providers.tts.registry import TTS_REGISTRY, register_tts
from scripts.dev.guide_shots.driver.fakes.audio import CannedLiveInput, CannedRecorder
from scripts.dev.guide_shots.driver.fakes.providers import (
    CANNED,
    CannedLLM,
    CannedScript,
    CannedSTT,
    CannedTTS,
)

#: The per-feature AI kinds the canned providers answer for.
_ROUTED_KINDS = ("text", "stt")


class CannedServices:
    """The canned microphone (for the whole run) and providers (per reviewer shot)."""

    def __init__(self, manager: Any) -> None:
        self._manager = manager
        self._routed: list[tuple[str, str]] = []
        self._tts_default = ""

    def replace_microphone(self) -> None:
        """Make every Voice Answer take record silence, from the next time it is enabled."""
        from omnia.plugins.reviewing import voice_answer

        voice_answer.MicRecorder = CannedRecorder  # type: ignore[misc,assignment]
        voice_answer.LiveMicInput = CannedLiveInput  # type: ignore[misc,assignment]

    def script(self, script: CannedScript) -> None:
        """What the canned providers answer from now on."""
        CannedSTT.script = script
        CannedLLM.script = script

    def route(self) -> None:
        """Register the canned providers and point every active feature's AI at them."""
        register_stt(CANNED)(CannedSTT)
        register_llm(CANNED)(CannedLLM)
        register_tts(CANNED)(CannedTTS)
        repo = self._manager.config
        for plugin in self._manager.plugins():
            if not self._manager.is_active(plugin.id):
                continue
            for need in getattr(plugin, "ai_needs", ()):
                if need.kind in _ROUTED_KINDS:
                    repo.set_ai_choice(plugin.id, need.kind, AIChoice(CANNED, ""))
                    self._routed.append((plugin.id, need.kind))
        self._tts_default = str(repo.tts_settings().provider)
        repo.set_active_tts(CANNED)

    def withdraw(self) -> None:
        """Put Omnia's defaults back and take the canned names out of the registries."""
        repo = self._manager.config
        for plugin_id, kind in self._routed:
            repo.set_ai_choice(plugin_id, kind, AIChoice())
        self._routed.clear()
        if self._tts_default:
            repo.set_active_tts(self._tts_default)
            self._tts_default = ""
        # The registries have no way out, by design (a provider never leaves a real Anki); the
        # harness reaches into them so the next pane shot lists only the real providers.
        for registry in (STT_REGISTRY, LLM_REGISTRY, TTS_REGISTRY):
            registry._classes.pop(CANNED, None)
        self.script(CannedScript())
