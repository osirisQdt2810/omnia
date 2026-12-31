"""What a settings form's model fields offer: each kind's providers, endpoints and defaults.

A ``model_source`` field (``ConfigField.kind``) is drawn by the shared two-source control, which
offers a kind's providers, Builtin or Remote, with the user's own endpoints among the remote
ones; and, where the field allows it, Omnia's default with what it resolves to now. Sentence
embedding (``embeddings``) has no shipped provider: it offers the endpoints alone. The
endpoints and the defaults are this computer's settings, so the host reads them
(:meth:`ModelChoices.read`) and hands them to the pure payload builder, as it hands in the
collection's names (:class:`~omnia.gui.shell.settings.form.choices.collection.CollectionChoices`).

Pure until it reads: importing it touches no settings and no ``aqt``.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.hub.views import ModelSources, ProviderOffer
from omnia.core.intelligence.providers.presets import AI_KINDS, AUTO_VOICES, AIChoice

if TYPE_CHECKING:  # pragma: no cover - typing only
    from omnia.core.components.config import ConfigRepository
    from omnia.core.intelligence.providers.hub import ProviderConfigs

logger = get_logger()

#: Where ``default_models`` keeps each kind's default: Text-to-speech is its "sound", and
#: translation follows the default text model (ADR-176).
_DEFAULT_KEYS = {
    "text": "text",
    "image": "image",
    "stt": "stt",
    "tts": "sound",
    "translate": "text",
}


@dataclass(frozen=True)
class ModelChoices:
    """This computer's endpoints and Omnia's default per kind, for the model fields.

    Attributes:
        endpoints: The user's own endpoint ids (``custom:<label>``), offered as Remote.
        defaults: Omnia's default per kind (``text``, ``image``, ``stt``, ``tts``,
            ``embeddings``, ``translate``, ``vad``) as ``{provider, model}``, said beside the "Omnia's default" choice.
        served: Each endpoint's model per kind (its card's), listed under it.
        offer: Which shipped providers can be used here (``ProviderOffer``); None offers all.
    """

    endpoints: tuple[str, ...] = ()
    defaults: Mapping[str, Mapping[str, str]] = field(default_factory=dict)
    #: Each endpoint's model per kind, as its card in Keys names it: offered under it, and
    #: kept beside what the endpoint itself lists.
    served: Mapping[tuple[str, str], tuple[str, ...]] = field(default_factory=dict)
    #: The shipped providers that can be set up or are set up here: the only ones listed.
    offer: Optional[ProviderOffer] = None
    #: What kind of endpoint each id is (§5.4), for the picker's hint and its CPU | GPU level.
    endpoint_kinds: Optional[Callable[[str], Any]] = None
    #: Reads a stored ``(kind, choice)`` as the hub does: a deleted local engine's choice as
    #: the endpoint that runs it now (``LegacyChoiceTranslator.of_kind``). None: as stored.
    translate: Optional[Callable[[str, AIChoice], AIChoice]] = None
    #: The languages ``[tts.auto_voices]`` gives a voice: Auto-detect is one of a feature's
    #: sound voices only while there is one (:meth:`preset_sources`).
    auto_voices: tuple[str, ...] = ()

    @classmethod
    def read(cls, repo: ConfigRepository) -> ModelChoices:
        """``repo``'s endpoints and defaults, or none when they cannot be read.

        Never raises: a form that cannot list them still opens, its model fields offering the
        shipped providers, and Save still works.
        """
        from omnia.core.intelligence.providers.hub import ProviderConfigs
        from omnia.core.intelligence.providers.hub.auto_voice import AutoVoiceMap
        from omnia.core.intelligence.providers.hub.views import endpoint_kinds_reader
        from omnia.core.intelligence.providers.hub.views.accounts import default_models
        from omnia.core.intelligence.providers.infer.legacy_choices import (
            LegacyChoiceTranslator,
        )

        try:
            llm = repo.llm_settings()
            tts, stt = repo.tts_settings(), repo.stt_settings()
            found = default_models(llm, tts, stt)
        except Exception:
            logger.exception("settings: could not read the providers for model fields")
            return cls()
        defaults = {kind: found.get(key, {}) for kind, key in _DEFAULT_KEYS.items()}
        defaults["embeddings"] = _configured_default(
            repo, ProviderConfigs.embeddings_default
        )
        defaults["vad"] = _configured_default(repo, ProviderConfigs.vad_default)
        endpoints = tuple(llm.custom_providers())
        served = {
            (endpoint, kind): tuple(llm.endpoint_models(endpoint, kind))
            for endpoint in endpoints
            for kind in (*AI_KINDS, "vad")
        }
        return cls(
            endpoints=endpoints,
            defaults=defaults,
            served=served,
            offer=ProviderOffer(llm, tts, stt),
            endpoint_kinds=endpoint_kinds_reader(repo),
            translate=LegacyChoiceTranslator(repo).of_kind,
            auto_voices=tuple(AutoVoiceMap(tts.auto_voices).languages()),
        )

    def sources(
        self,
        kind: str,
        *,
        offers_default: bool = False,
        auto_voices: tuple[str, ...] = (),
        inherit_voice: str = "",
    ) -> ModelSources:
        """What a field choosing a ``kind`` model offers (Omnia's default only if asked, said
        with ``inherit_voice`` when one is kept with it, else with its own voice; and the
        Auto-detect voice for ``auto_voices``' languages)."""
        inherited = None
        if offers_default:
            default = self.defaults.get(kind, {})
            inherited = (
                str(default.get("provider", "") or ""),
                str(default.get("model", "") or ""),
                str(default.get("mode", "") or ""),
                inherit_voice or str(default.get("voice", "") or ""),
            )
        registry = _registry(kind)
        if self.offer is not None:
            registry = self.offer.registry(kind, registry)
        return ModelSources(
            registry,
            self.endpoints,
            endpoint_kinds=self.endpoint_kinds,
            inherited=inherited,
            endpoint_models=lambda endpoint: self.served.get((endpoint, kind), ()),
            kind=kind,
            remote_models=_curated(kind),
            auto_voices=auto_voices,
        )

    def preset_sources(
        self, kind: str, choice: Optional[AIChoice] = None
    ) -> ModelSources:
        """What a feature's own ``kind`` choice offers (ADR-034): Omnia's default first, and
        for sound (``tts``) the Auto-detect voice while ``[tts.auto_voices]`` gives a language
        a voice. Omnia's default is said with Auto-detect when ``choice`` keeps that voice with
        it (an older Sound choice, read as one)."""
        sound = kind == "tts"
        keeps_auto = (
            sound and choice is not None and not choice.provider and choice.auto_voice
        )
        return self.sources(
            kind,
            offers_default=True,
            auto_voices=self.auto_voices if sound else (),
            inherit_voice=AUTO_VOICES if keeps_auto else "",
        )

    def shown(self, kind: str, raw: Mapping[str, Any]) -> dict[str, str]:
        """The stored ``{provider, model, mode?}`` a ``kind`` picker starts on: as the hub reads it.

        A deleted local engine's choice (``faster_whisper``) is read as the endpoint and model
        that run it now. One that cannot be (no local endpoint added yet, a removed endpoint) is
        handed on as stored: the picker shows it as Omnia's default without ever offering it,
        and hands the stored pair back until the learner picks, so saving the form beside it
        never rewrites it (ADR-010). Nothing is written here.
        """
        choice = AIChoice.from_raw(raw) or AIChoice()
        if not choice.provider or self.offers(kind, choice.provider):
            return choice.to_raw()
        try:
            translated = self.translate(kind, choice) if self.translate else choice
        # Boundary: no local endpoint to translate it to (ProviderError), or a broken section.
        except Exception:
            translated = choice
        if translated.provider and self.offers(kind, translated.provider):
            return translated.to_raw()
        return choice.to_raw()

    def offers(self, kind: str, provider: str) -> bool:
        """Whether a ``kind`` field offers ``provider``: one of the kind's, or an endpoint.

        What a posted choice is checked against: a name the control never offered here (a
        removed endpoint, a payload made up) would only fail later, when a call builds it.
        """
        return provider in _registry(kind) or provider in self.endpoints


def _configured_default(
    repo: Any, default: Callable[[ProviderConfigs], AIChoice]
) -> dict[str, str]:
    """A default only the configured endpoints can give (sentence embedding, voice activity) as
    ``{provider, model, mode?}``; blank when it cannot be read, which costs the words beside
    "Omnia's default", never the form."""
    from omnia.core.intelligence.providers.hub import ProviderConfigs

    try:
        return default(ProviderConfigs(repo)).to_raw()
    # Boundary: the form still opens, its other model fields as they are.
    except Exception:
        logger.exception("settings: could not read a default model")
        return {}


def _curated(kind: str) -> Any:
    """The models Omnia knows a shipped remote provider has for ``kind``: the curated text and
    image models (translation offers the text ones), a cloud speech service's models; None:
    the class's own.
    """
    if kind == "stt":
        from omnia.core.intelligence.providers.stt import CLOUD_STT_MODELS

        return lambda provider: CLOUD_STT_MODELS.get(provider, ())
    if kind not in ("text", "image", "translate"):
        return None
    from omnia.core.intelligence.providers.hub.views.catalog import models_for

    listed = "text" if kind == "translate" else kind
    return lambda provider: models_for(provider, listed)


def _registry(kind: str) -> Mapping[str, Any]:
    """The providers of ``kind``: speech-to-text, text-to-speech, none for sentence embedding
    and sounds (only the user's endpoints have them, ADR-071, ADR-101), the language models that
    make images for ``image``, else every language model. A voice-activity model (``vad``) and
    a scoring model (``score``, omnia-infer 1.3) are an endpoint's only too (ADR-109).
    Translation (``translate``) has the language models and the translation services (ADR-176).
    """
    if kind in ("embeddings", "phonemes", "vad", "score"):
        return {}
    if kind == "stt":
        from omnia.core.intelligence.providers.stt import STT_REGISTRY

        return STT_REGISTRY
    if kind == "tts":
        from omnia.core.intelligence.providers.tts.registry import TTS_REGISTRY

        return TTS_REGISTRY
    from omnia.core.intelligence.providers.llm.registry import LLM_REGISTRY

    if kind == "image":
        from omnia.core.intelligence.providers.hub.views.catalog import (
            KIND_IMAGE,
            providers_for,
        )

        return {
            name: LLM_REGISTRY[name]
            for name in providers_for(KIND_IMAGE)
            if name in LLM_REGISTRY
        }
    if kind == "translate":
        from omnia.core.intelligence.providers.translate import TRANSLATION_REGISTRY

        return {**LLM_REGISTRY, **TRANSLATION_REGISTRY}
    return LLM_REGISTRY
