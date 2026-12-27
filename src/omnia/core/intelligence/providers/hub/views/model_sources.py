"""What a model picker offers: one ordered list of providers, each with its models (pure).

Every provider is reached over the network (ADR-071): a cloud provider of the kind, with the
models Omnia knows it has, or one of the user's own endpoints, whose models the control asks the
endpoint itself for (``live``: :class:`~omnia.core.intelligence.providers.endpoints.model_listing.
EndpointModelLister`, through the page's ``omniaModelLoader``). The learner never types a model
name. :class:`ModelSources` builds what the shared control (``gui/shell/kit/web/model-source.js``) draws,
each provider named and ordered by :class:`~omnia.core.intelligence.providers.hub.views.provider_labels.
ProviderLabels`; the value it gives back is a plain ``{provider, model}`` pair, the same ids a
hub is asked with — and, for an endpoint that runs each model in a mode of its own (omnia-infer),
``mode`` (ADR-067).

A choice that may also be left to Omnia (a feature's own choice for one kind of AI work) offers a
third source, **Omnia's default**: the blank pair, shown with what it resolves to now
("Omnia's default — my-mac · kokoro-82m · af_heart").

Sound (``tts``) is always three levels, for every provider: Provider → Model → Voice. A cloud
provider lists its TTS models (the one it has, unnamed, for Edge or Google) and, per model, its
voices; an endpoint lists its installed TTS models, and the voices of the one chosen are asked
of it (``voices_of``, :class:`~.model_list_request.ModelListRequest`). The value then carries
``voice`` too. Auto-detect (each text in the voice its language is mapped to) is one of those
voices, under any model, never a provider of its own.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from typing import Any, Optional

from omnia.core.intelligence.providers.hub.views.provider_labels import ProviderLabels
from omnia.core.intelligence.providers.presets import AUTO_VOICES
from omnia.core.language.i18n import Text, t, tr

#: The sound voice that speaks each text in the voice its language is mapped to (Auto-detect).
AUTO_VOICES_LABEL = Text("Auto-detect (per language)", "Tự nhận diện (theo ngôn ngữ)")
#: That voice with the languages that have one (``{langs}``: "ar, en, vi").
AUTO_VOICES_LANGS = Text("Auto-detect ({langs})", "Tự nhận diện ({langs})")

#: The control's words (``gui/shell/kit/web/model-source.js`` holds none of its own).
LABELS = {
    "provider": Text("Provider", "Nhà cung cấp"),
    "model": Text("Model", "Model"),
    "model_default": Text("(default)", "(mặc định)"),
    "inherit": Text("Omnia’s default", "Mặc định của Omnia"),
    "loading": Text("Loading models…", "Đang tải danh sách model…"),
    # The third column of the full layout: where an endpoint with modes runs the model (CPU |
    # GPU).
    "mode": Text("Mode", "Chế độ"),
    # A mode the endpoint cannot run, said where it is offered; ``{mode}`` is CPU or GPU,
    # ``{reason}`` the server's reason.
    "mode_unsupported": Text(
        "{mode} — not supported: {reason}", "{mode} — không hỗ trợ: {reason}"
    ),
    # A mode the endpoint runs, with no model of this kind in it.
    "mode_empty": Text(
        "No model for this in {mode} mode",
        "Không có model cho việc này ở chế độ {mode}",
    ),
    # An endpoint chosen with no model yet (an older stored choice): what the button says.
    "pick_model": Text("pick a model", "hãy chọn một model"),
    # Nothing offers a model of this kind: a field with no default to stand in for it.
    "no_endpoint": Text(
        "No server for this yet: add one in Keys",
        "Chưa có server cho việc này: thêm ở Key",
    ),
    # Sound's third level (Provider → Model → Voice).
    "voice": Text("Voice", "Giọng"),
    "voice_default": Text("(model's own voice)", "(giọng riêng của model)"),
    "loading_voices": Text("Loading voices…", "Đang tải danh sách giọng…"),
    # Auto-detect, one of every model's voices: named alone, or with its languages.
    "voice_auto": AUTO_VOICES_LABEL,
    "voice_auto_langs": AUTO_VOICES_LANGS,
    # A page that cannot ask an endpoint (none should be left): where its models are set.
    "no_loader": Text(
        "This endpoint's models are listed in AI settings → 🔑 Keys.",
        "Danh sách model của endpoint này nằm trong Cài đặt AI → 🔑 Key.",
    ),
}


class ModelSources:
    """One kind's providers, ordered and labelled, with their models.

    Args:
        registry: The kind's registry; a class's ``offered_models`` are its curated models.
        endpoints: The user's own endpoint ids (``custom:<label>``), offered live.
        endpoint_kinds: What kind of endpoint each id is (:class:`~omnia.core.intelligence.providers.hub.views.
            endpoint_kinds.EndpointKind`) — an omnia-infer endpoint opens a CPU | GPU level
            (ADR-067); any other provider opens its models directly. ``None``: no endpoint here
            ever offers modes (a bare registry, a snapshot hub).
        inherited: What Omnia's default for the kind resolves to now, ``(provider, model)``,
            ``(provider, model, mode)`` or, for sound, ``(provider, model, mode, voice)``
            (:meth:`inherit_label`'s arguments), for a choice that may be left to it; None
            (the default) offers no such source.
        endpoint_models: The models an endpoint is known to serve for this kind (its card's,
            ``LLMSettings.endpoint_models``), offered until the control has asked the endpoint.
        kind: The kind of AI work (``text``, ``image``, ``stt``, ``tts``, ``embeddings``): what
            the control asks an endpoint for.
        remote_models: The models a shipped provider offers (its curated list); by default its
            class's ``offered_models``.
        auto_voices: For a sound choice: the languages ``[tts.auto_voices]`` gives a voice.
            With any, Auto-detect is offered among every model's voices
            (:data:`~omnia.core.intelligence.providers.presets.AUTO_VOICES`).
        remote_voices: A shipped TTS provider's voices (each with the model it speaks with);
            by default its curated ones. Only read for ``tts``.
    """

    def __init__(
        self,
        registry: Mapping[str, type],
        endpoints: Iterable[str] = (),
        *,
        endpoint_kinds: Optional[Callable[[str], Any]] = None,
        inherited: Optional[tuple[str, ...]] = None,
        endpoint_models: Callable[[str], Sequence[str]] = lambda _endpoint: (),
        kind: str = "",
        remote_models: Optional[Callable[[str], Sequence[str]]] = None,
        auto_voices: Sequence[str] = (),
        remote_voices: Optional[Callable[[str], Sequence[Any]]] = None,
    ) -> None:
        from omnia.core.intelligence.providers.tts.voices import (
            offered_voices,
            tts_models,
        )

        self._registry = registry
        self._endpoint_models = endpoint_models
        self._kind = kind
        self._remote_models = remote_models or (
            tts_models
            if kind == "tts"
            else lambda name: tuple(getattr(registry.get(name), "offered_models", ()))
        )
        self._remote_voices = remote_voices or offered_voices
        self._endpoint_kinds = endpoint_kinds or (lambda _name: None)
        self._labels = ProviderLabels(registry, endpoint_kinds)
        self._endpoints = list(endpoints)
        self._inherited = inherited
        self._auto_voices = tuple(auto_voices)

    @staticmethod
    def labels() -> dict[str, str]:
        """:data:`LABELS` in the interface language, for the control."""
        return {key: tr(text) for key, text in LABELS.items()}

    def payload(self) -> dict[str, Any]:
        """``{"kind", "providers": [...]}``, each ``{id, label, hint, modes, live, models}``.

        ``models`` is ``[{value, label}]``: a shipped provider's curated models, and for one of
        the user's endpoints (``"live": true``) the models its card names, until the control has
        the endpoint's own list. ``modes`` is whether this provider runs each model in a mode of
        its own (an omnia-infer endpoint, ADR-067) — the control then opens CPU | GPU before the
        model. With ``inherited``, also ``"inherit": {"label"}``: Omnia's default and what it
        resolves to now. Sound also has ``"auto_voice": {"value", "label", "offered"}``:
        Auto-detect, offered among each model's voices while ``auto_voices`` names a language,
        and named on a choice that keeps it either way.
        """
        ordered = self._labels.ordered([*sorted(self._registry), *self._endpoints])
        providers = [self._entry(name) for name in ordered]
        payload: dict[str, Any] = {"kind": self._kind, "providers": providers}
        if self._kind == "tts":
            payload["auto_voice"] = {
                "value": AUTO_VOICES,
                "label": self.auto_voice_label(self._auto_voices),
                "offered": bool(self._auto_voices),
            }
        if self._inherited is not None:
            payload["inherit"] = {"label": self.inherit_label(*self._inherited)}
        return payload

    @staticmethod
    def auto_voice_label(langs: Sequence[str]) -> str:
        """Auto-detect with its languages ("Auto-detect (ar, en, vi)"), else per language."""
        if not langs:
            return tr(AUTO_VOICES_LABEL)
        return tr(AUTO_VOICES_LANGS.format(langs=", ".join(langs)))

    def _entry(self, name: str) -> dict[str, Any]:
        live = name in self._endpoints
        models = (
            [
                {"value": model, "label": model}
                for model in self._endpoint_models(name)
                if not self._sounds_only(model)
            ]
            if live
            else [
                {"value": model, "label": model or tr(LABELS["model_default"])}
                for model in self._remote_models(name)
            ]
        )
        kind = self._endpoint_kinds(name)
        entry: dict[str, Any] = {
            "id": name,
            "label": self._labels.label(name),
            "hint": self._labels.hint(name),
            "modes": bool(getattr(kind, "omnia_infer", False)),
            "models": models,
        }
        if live:
            entry["live"] = True
        elif self._kind == "tts":
            # Its voices, each with the model it speaks with ("": any of its models).
            entry["voices"] = [
                {"value": voice.voice, "label": voice.label, "model": voice.model}
                for voice in self._remote_voices(name)
            ]
        return entry

    def _sounds_only(self, model: str) -> bool:
        """Whether ``model`` hears sounds only: never offered as a speech-to-text model."""
        from omnia.core.intelligence.providers.stt.phonemes import PhonemeModels

        return self._kind == "stt" and PhonemeModels.hears_sounds_only(model)

    def inherit_label(
        self, provider: str, model: str, mode: str = "", voice: str = ""
    ) -> str:
        """``"Omnia’s default — my-mac · kokoro-82m · GPU · af_heart"`` (the mode where an
        endpoint runs it, the voice for sound), or the bare words when unknown.

        Provider labels and model ids are names, never translated, so they are joined as they
        are; only the sentence around them is a pair.
        """
        shown = (
            self._labels.label(provider) if provider else "",
            model,
            mode.upper() if model else "",
            self.auto_voice_label(self._auto_voices) if voice == AUTO_VOICES else voice,
        )
        resolved = " · ".join(part for part in shown if part)
        if not resolved:
            return tr(LABELS["inherit"])
        return t(
            "Omnia’s default — {choice}",
            "Mặc định của Omnia — {choice}",
            choice=resolved,
        )
