"""``LegacyChoiceTranslator``: a stored choice naming a deleted local engine, read as the
learner's local omnia-infer endpoint and its 0.6 model id (§5.4, ADR-010/ADR-022).

0.6 deletes the local engines piper, kokoro, viet-tts and faster-whisper (§5.1): their model now
runs in omnia-infer, reached like any other endpoint. Stored ids are never rewritten on read
(ADR-022's per-machine rule — a synced choice stays whatever it was written as), so every place
that resolves a stored ``{provider, model}`` for one of these four runs it through here first.
**There is no implicit local provider (D2).** With no local omnia-infer endpoint added yet (not
installed, or installed but not added in 🔑 Keys), using the choice raises a bilingual
:class:`~omnia.core.intelligence.providers.errors.ProviderError` naming the three steps in order: install
omnia-infer, add its endpoint in Keys, pick the model there.
"""

from __future__ import annotations

from typing import Any

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.presets import AIChoice
from omnia.core.language.i18n import Text

#: "«engine»" now runs in omnia-infer: install it, add its endpoint, pick «model» there.
_NO_LOCAL_ENDPOINT = Text(
    "“{engine}” now runs in omnia-infer: install it (AI settings → Local models), add its "
    "endpoint in 🔑 Keys, then pick {model} there.",
    "“{engine}” giờ chạy trong omnia-infer: hãy cài nó (Cài đặt AI → Model trên máy), thêm "
    "endpoint của nó trong 🔑 Key, rồi chọn {model} ở đó.",
)
#: ``[tts.viettts].base_url``'s pre-0.6 default (the deleted ``VietTTSSettings.base_url``):
#: every section saved while that model still existed carries this value whether the learner
#: ever touched it or not, so — unlike kokoro, whose default is empty — it alone is never a
#: signal of a learner's own remote server (§5.4).
_VIETTTS_LOCAL_DEFAULT = "http://localhost:8298/v1"


class LegacyChoiceTranslator:
    """Translates a stored ``faster_whisper``/``piper``/``kokoro``/``viettts`` choice.

    Args:
        repo: A :class:`~omnia.core.components.config.repository.ConfigRepository`-like object: its
            ``raw_section`` (the OLD provider table, read untyped since the settings models for
            these engines are gone) and ``llm_settings`` (the local endpoint's card). Typed
            ``Any`` to avoid a hard import cycle with ``omnia.core.components.config``.
    """

    def __init__(self, repo: Any) -> None:
        self._repo = repo

    def local_endpoint(self) -> str:
        """``custom:<label>`` of THIS computer's own omnia-infer endpoint, or ``""`` (D2)."""
        from omnia.core.system.native_runtimes.omnia_infer.served_endpoints import (
            ServedEndpoints,
        )

        served = ServedEndpoints(self._repo).providers()
        return served[0] if served else ""

    def of_kind(self, kind: str, choice: AIChoice) -> AIChoice:
        """A stored ``kind`` choice (``stt``, ``tts``) as the hub reads it: a deleted engine's
        translated (:meth:`stt`, :meth:`tts`), any other as it is.

        A Kokoro or viet-tts server of the learner's own (:meth:`remote_tts_config`) is no
        endpoint a picker lists, so it is left as it is. Raises :class:`ProviderError` like
        :meth:`stt` and :meth:`tts` when no local endpoint was added.
        """
        if kind == "stt":
            return self.stt(choice)
        if kind == "tts" and self.remote_tts_config(choice.provider) is None:
            return self.tts(choice)
        return choice

    def stt(self, choice: AIChoice) -> AIChoice:
        """``faster_whisper`` · any size → the local endpoint · ``whisper-<size>`` (§5.4)."""
        if choice.provider != "faster_whisper":
            return choice
        raw = self._raw("stt", "faster_whisper")
        size = choice.model or str(raw.get("model", "") or "small.en")
        mode = "gpu" if str(raw.get("device", "") or "") == "cuda" else "cpu"
        return self._resolved(f"whisper-{size}", mode, engine="faster-whisper")

    def tts(self, choice: AIChoice) -> AIChoice:
        """``piper``/``kokoro``/``viettts`` → the local endpoint's 0.6 model id (§5.4).

        A remote Kokoro or viet-tts server of the learner's own is a different case
        (:meth:`remote_tts_config`), checked by the caller first: by the time ``kokoro`` or
        ``viettts`` reaches here, it is never that.
        """
        if choice.provider == "piper":
            return self._piper(choice)
        if choice.provider == "kokoro":
            return self._kokoro(choice)
        if choice.provider == "viettts":
            # omnia-infer 1.8 speaks Vietnamese with VieNeu-TTS; viet-tts is gone from it.
            return self._resolved("vieneu-tts-v3-turbo", "cpu", engine="viet-tts")
        return choice

    def remote_tts_config(self, name: str, voice: str = "") -> dict[str, Any] | None:
        """``kokoro``/``viettts`` pointed at the learner's OWN server, flattened as an
        ``openai_compatible`` config — the one case the §5.4 translation leaves OUTSIDE
        omnia-infer, since it was never the managed runtime's. ``None`` for every other
        choice, or one of these two with nothing of the learner's own set (the caller then
        resolves through :meth:`tts` instead).

        ``viettts``'s old default (``http://localhost:8298/v1``,
        :data:`_VIETTTS_LOCAL_DEFAULT`) does not count as "the learner's own": unlike
        kokoro's empty default, every untouched/synced section already carries it, so
        treating it as remote would misroute every learner who never pointed viet-tts
        anywhere else.
        """
        if name not in ("kokoro", "viettts"):
            return None
        raw = self._raw("tts", name)
        base_url = str(raw.get("base_url", "") or "")
        if not base_url or (name == "viettts" and base_url == _VIETTTS_LOCAL_DEFAULT):
            return None
        saved_voice = str(raw.get("voice", "") or "")
        model = "kokoro" if name == "kokoro" else str(raw.get("model", "") or "tts-1")
        return {
            "provider": "openai_compatible",
            "base_url": base_url,
            "model": model,
            "voice": voice or saved_voice,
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
