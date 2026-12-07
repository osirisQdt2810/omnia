"""``LegacyChoiceTranslator``: a stored choice naming a deleted local engine, read as the
learner's local omnia-infer endpoint and its 0.6 model id (§5.4, ADR-010/ADR-022).

0.6 deletes the local engines piper, kokoro, viet-tts and faster-whisper (§5.1): their model now
runs in omnia-infer, reached like any other endpoint. Stored ids are never rewritten on read
(ADR-022's per-machine rule — a synced choice stays whatever it was written as), so every place
that resolves a stored ``{provider, model}`` for one of these four runs it through here first.
**There is no implicit local provider (D2).** With no local omnia-infer endpoint added yet (not
installed, or installed but not added in 🔑 Keys), using the choice raises a bilingual
:class:`~omnia.core.providers.errors.ProviderError` naming the three steps in order: install
omnia-infer, add its endpoint in Keys, pick the model there.
"""

from __future__ import annotations

from typing import Any

from omnia.core.i18n import Text
from omnia.core.providers.errors import ProviderError
from omnia.core.providers.presets import AIChoice

#: "«engine»" now runs in omnia-infer: install it, add its endpoint, pick «model» there.
_NO_LOCAL_ENDPOINT = Text(
    "“{engine}” now runs in omnia-infer: install it (AI settings → Native runtimes), add its "
    "endpoint in 🔑 Keys, then pick {model} there.",
    "“{engine}” giờ chạy trong omnia-infer: hãy cài nó (Cài đặt AI → Runtime cục bộ), thêm "
    "endpoint của nó trong 🔑 Key, rồi chọn {model} ở đó.",
)


class LegacyChoiceTranslator:
    """Translates a stored ``faster_whisper``/``piper``/``kokoro``/``viettts`` choice.

    Args:
        repo: A :class:`~omnia.core.config.repository.ConfigRepository`-like object: its
            ``raw_section`` (the OLD provider table, read untyped since the settings models for
            these engines are gone) and ``llm_settings`` (the local endpoint's card). Typed
            ``Any`` to avoid a hard import cycle with ``omnia.core.config``.
    """

    def __init__(self, repo: Any) -> None:
        self._repo = repo

    def local_endpoint(self) -> str:
        """``custom:<label>`` of THIS computer's own omnia-infer endpoint, or ``""`` (D2)."""
        from omnia.core.runtime.omnia_infer.served_endpoints import ServedEndpoints

        served = ServedEndpoints(self._repo).providers()
        return served[0] if served else ""

    def stt(self, choice: AIChoice) -> AIChoice:
        """``faster_whisper`` · any size → the local endpoint · ``whisper-<size>`` (§5.4)."""
        if choice.provider != "faster_whisper":
            return choice
        raw = self._raw("stt", "faster_whisper")
        size = choice.model or str(raw.get("model", "") or "small.en")
        mode = "gpu" if str(raw.get("device", "") or "") == "cuda" else "cpu"
        return self._resolved(f"whisper-{size}", mode, engine="faster-whisper")

    def tts(self, choice: AIChoice) -> AIChoice:
        """``piper``/``kokoro``/``viettts`` → the local endpoint's 0.6 model id (§5.4)."""
        if choice.provider == "piper":
            return self._piper(choice)
        if choice.provider == "kokoro":
            return self._kokoro(choice)
        if choice.provider == "viettts":
            return self._resolved("viet-tts", "cpu", engine="viet-tts")
        return choice

    def embedder_config(self) -> dict[str, Any]:
        """``[embeddings]``'s own endpoint if chosen, else THIS computer's own, D2.

        Empty when neither exists: :meth:`~omnia.core.providers.hub.ProviderHub.embedder`'s
        caller then sees the same "no sentence-vectors model" message
        :class:`~omnia.core.providers.infer.embedder.InferEmbedder` raises for any endpoint with
        no model chosen — there being no endpoint at all is the same fact as one with nothing
        picked on it.
        """
        endpoint = self.local_endpoint()
        if not endpoint:
            return {}
        settings = self._repo.llm_settings().subsection(endpoint)
        return {
            "provider": "infer",
            "base_url": str(getattr(settings, "base_url", "") or ""),
            "api_key": str(getattr(settings, "api_key", "") or "none"),
            "runtime": str(getattr(settings, "runtime", "") or ""),
            "model": "all-minilm-l6-v2",
            "mode": "cpu",
        }

    # --- TTS engines ----------------------------------------------------------------------
    def _piper(self, choice: AIChoice) -> AIChoice:
        raw = self._raw("tts", "piper")
        path = choice.model or str(raw.get("model", "") or "")
        voice = _piper_voice_id(path)
        if not voice:
            # An absolute .onnx path this translation cannot read a voice id out of: kept as
            # saved rather than guessed at, so the learner picks a voice once instead of
            # silently getting the wrong one (§5.4's "pick a voice").
            return choice
        return self._resolved(f"piper-{voice}", "cpu", engine="piper")

    def _kokoro(self, choice: AIChoice) -> AIChoice:
        raw = self._raw("tts", "kokoro")
        if str(raw.get("base_url", "") or ""):
            # A remote Kokoro server of the learner's own: an ordinary OpenAI-compatible
            # endpoint, never omnia-infer's (§5.4).
            return AIChoice("openai_compatible", choice.model, choice.mode)
        device = str(raw.get("device", "") or "auto")
        # "auto" reads as "" (not said): the server's own choice — its GPU when it supports
        # one, else CPU — which is exactly what an empty mode already means for an endpoint
        # with modes.
        mode = (
            "" if device == "auto" else ("gpu" if device in ("cuda", "mps") else "cpu")
        )
        return self._resolved("kokoro-82m", mode, engine="kokoro")

    # --- internals -------------------------------------------------------------------------
    def _raw(self, domain: str, provider: str) -> dict[str, Any]:
        section = self._repo.raw_section(domain)
        sub = section.get(provider, {}) if isinstance(section, dict) else {}
        return sub if isinstance(sub, dict) else {}

    def _resolved(self, model: str, mode: str, *, engine: str) -> AIChoice:
        endpoint = self.local_endpoint()
        if not endpoint:
            raise ProviderError(_NO_LOCAL_ENDPOINT.format(engine=engine, model=model))
        return AIChoice(endpoint, model, mode)


def _piper_voice_id(path: str) -> str:
    """The voice id out of a stored piper ``model`` value, or ``""`` for an absolute path.

    A bare voice (``"vi_VN-vais1000-medium"``, with or without ``.onnx``) is what 0.5's picker
    stored; an absolute path (any ``/`` or ``\\``) is a hand-edited one this cannot resolve to
    a catalog id.
    """
    path = path.strip()
    if not path or "/" in path or "\\" in path:
        return ""
    return path[: -len(".onnx")] if path.endswith(".onnx") else path
