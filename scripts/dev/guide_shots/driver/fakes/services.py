"""Puts the canned microphone and providers in place, and takes them away (:class:`CannedServices`).

The microphone is replaced once, on the modules that bind Anki's recorder (Voice Answer's, the
seam its own tests use, and the speech playground's): every take after that records silence.

The providers, per shot:

* **every shot** runs on shadows (:meth:`CannedServices.shadow`): each registered provider class
  is swapped for its canned shadow, which reads exactly like it in the settings pages and answers
  from the shot's :class:`~.providers.CannedScript`, and omnia-infer's scorer is the canned
  :class:`~.providers.CannedScorer`. Nothing a shot does (a Run test, a re-check model, an
  Auto-detect voice, the Assistant's model, a fit to the answer) reaches a network, a key or a
  download, and no runtime is woken for it;
* a shot **outside the settings window** is also routed (:meth:`CannedServices.route`): the
  canned providers are registered as :data:`~.providers.CANNED`, each active feature's text and
  speech-to-text choices point at it, and Omnia's text-to-speech default too.

Afterwards everything goes back: the real classes, the runtimes' wakers (held asleep meanwhile:
they start nothing, and still say which addresses they serve), Omnia's default choices, and the
canned name leaves the registries, because the settings pages list every registered provider and
a pane shot must show only the real ones.
"""

from __future__ import annotations

from typing import Any

from omnia.core.intelligence.providers.infer import hearing
from omnia.core.intelligence.providers.llm.registry import LLM_REGISTRY, register_llm
from omnia.core.intelligence.providers.presets import AIChoice
from omnia.core.intelligence.providers.stt.registry import STT_REGISTRY, register_stt
from omnia.core.intelligence.providers.tts.registry import TTS_REGISTRY, register_tts
from omnia.core.system.native_runtimes.wakers import RUNTIME_WAKERS
from scripts.dev.guide_shots.driver.fakes.audio import CannedLiveInput, CannedRecorder
from scripts.dev.guide_shots.driver.fakes.providers import (
    CANNED,
    CannedLLM,
    CannedProvider,
    CannedScorer,
    CannedScript,
    CannedSpeech,
    CannedSTT,
    CannedTTS,
)

#: The per-feature AI kinds the canned providers answer for when routed.
_ROUTED_KINDS = ("text", "stt")
#: Each registry, by the kind a shadow is built for.
_REGISTRIES = (("llm", LLM_REGISTRY), ("tts", TTS_REGISTRY), ("stt", STT_REGISTRY))
#: The Assistant's own AI consumer (its Model section), which an ``ask`` step answers as.
_ASSISTANT = "assistant"


class _Asleep:
    """A runtime's waker for the length of a shot: it never starts the runtime, and it still
    answers which addresses the runtime serves."""

    def __init__(self, waker: Any) -> None:
        self._waker = waker

    def wake(self) -> None:
        """Nothing: no shot starts a runtime."""

    def serves(self, base_url: str) -> bool:
        serves = getattr(self._waker, "serves", None)
        return bool(serves(base_url)) if callable(serves) else False


class CannedServices:
    """The canned microphone (for the whole run) and providers (per shot)."""

    def __init__(self, manager: Any) -> None:
        self._manager = manager
        self._routed: list[tuple[str, str]] = []
        self._tts_default = ""
        self._real: list[tuple[Any, str, type[Any]]] = []
        self._wakers: dict[str, Any] = {}
        self._assistant_choice = False
        self._scorer: Any = None
        self._script = CannedScript()
        CannedProvider.play(self._script)

    # --- the microphone ------------------------------------------------------------------
    def replace_microphone(self) -> None:
        """Make every take record silence: Voice Answer's, and the speech playground's."""
        from omnia.gui.intelligence.settings.controllers.speech import speech_test
        from omnia.plugins.reviewing import voice_answer

        voice_answer.MicRecorder = CannedRecorder  # type: ignore[misc,assignment]
        voice_answer.LiveMicInput = CannedLiveInput  # type: ignore[misc,assignment]
        speech_test.MicRecorder = CannedRecorder  # type: ignore[misc,assignment]

    # --- what the shot's providers answer --------------------------------------------------
    def hear(
        self,
        take: CannedSpeech,
        *,
        recheck: CannedSpeech | None = None,
        voice: CannedSpeech | None = None,
        fit: dict[str, float] | None = None,
    ) -> None:
        """What the speech models hear from now on, in the take and in the synthetic voice,
        and how well the take fits each candidate the Scoring model is asked about."""
        self._script.take = take
        self._script.recheck = recheck
        self._script.voice = voice
        self._script.fit = dict(fit or {})

    def hear_step(self, step: Any) -> None:
        """What a ``heard`` (or ``speak``) step says the speech models hear."""
        recheck, voice = step.arg("recheck"), step.arg("voice")
        self.hear(
            CannedSpeech.of(
                {"transcript": step.arg("transcript"), "words": step.arg("words", [])}
            ),
            recheck=CannedSpeech.of(recheck) if recheck else None,
            voice=CannedSpeech.of(voice) if voice else None,
            fit={str(k): float(v) for k, v in (step.arg("fit") or {}).items()},
        )

    def add_reply(self, text: str, match: str = "") -> None:
        """The text model writes ``text`` for a prompt containing ``match`` (any, when empty)."""
        if match:
            self._script.replies.append((match, text))
        else:
            self._script.reply = text

    def answer_as(
        self, provider: str, model: str, reply: str, *, pause_after: int = 0
    ) -> None:
        """The Assistant answers with ``reply`` as ``provider``'s ``model`` (its Model choice).

        The provider is shadowed, so the answer is the script's; the pane's footer names it.
        """
        self._manager.config.set_ai_choice(
            _ASSISTANT, "text", AIChoice(provider, model)
        )
        self._assistant_choice = True
        self._script.reply = reply
        self._script.pause_after = pause_after

    # --- in place, and away ----------------------------------------------------------------
    def shadow(self) -> None:
        """Swap every registered provider class for its canned shadow, and hold the wakers."""
        for kind, registry in _REGISTRIES:
            shadows: dict[type[Any], type[Any]] = {}
            for name in list(registry):
                real = registry[name]
                if real.__module__.startswith("scripts."):
                    continue  # the canned providers themselves
                if real not in shadows:
                    shadows[real] = CannedScript.shadow_of(real, kind)
                # The registries have no way to swap a class, by design: the harness reaches in.
                registry._classes[name] = shadows[real]
                self._real.append((registry, name, real))
        # A shadow needs no server: an endpoint served by a local runtime must not start it.
        # Each waker still says which addresses it serves, so a card in Keys still knows this
        # computer's runtime (ADR-068); its wake does nothing.
        self._wakers = dict(RUNTIME_WAKERS)
        for name, waker in self._wakers.items():
            RUNTIME_WAKERS[name] = _Asleep(waker)
        # The hub builds the scorer from this name at each call (``transcript_scorer``).
        self._scorer = hearing.InferScorer
        hearing.InferScorer = CannedScorer  # type: ignore[misc,assignment]
        self._drop_built()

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
        """Put Omnia's defaults and the real classes back; start the next shot's script."""
        repo = self._manager.config
        for plugin_id, kind in self._routed:
            repo.set_ai_choice(plugin_id, kind, AIChoice())
        self._routed.clear()
        if self._assistant_choice:
            repo.set_ai_choice(_ASSISTANT, "text", AIChoice())
            self._assistant_choice = False
        if self._tts_default:
            repo.set_active_tts(self._tts_default)
            self._tts_default = ""
        for registry, name, real in self._real:
            registry._classes[name] = real
        self._real.clear()
        RUNTIME_WAKERS.update(self._wakers)
        self._wakers = {}
        if self._scorer is not None:
            hearing.InferScorer = self._scorer  # type: ignore[misc]
            self._scorer = None
        for _kind, registry in _REGISTRIES:
            registry._classes.pop(CANNED, None)
        # A stream held at ``pause_after`` lets go; the next shot starts from a fresh script.
        self._script.released.set()
        self._script = CannedScript()
        CannedProvider.play(self._script)
        self._drop_built()

    def _drop_built(self) -> None:
        """Forget the providers the hub built: they were built from the classes just swapped.

        The hub keeps what it builds (a token source is costly to warm), and has no way to be
        told to forget, by design; the harness reaches into its cache.
        """
        cache = getattr(getattr(self._manager, "_providers", None), "_cache", None)
        if cache is not None:
            with cache._lock:
                cache._entries.clear()
