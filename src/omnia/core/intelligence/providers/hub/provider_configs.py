"""The settings a hub reads, and the flat config each provider kind is built from."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Optional, cast

from pydantic import BaseModel

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.hub.usage.sound_source import SoundSource
from omnia.core.intelligence.providers.presets import AIChoice
from omnia.core.language.i18n import Text

if TYPE_CHECKING:
    from omnia.core.components.config.models import (
        EmbeddingSettings,
        LLMSettings,
        STTSettings,
        TTSSettings,
    )

#: What a use of the retired ``openai_compatible`` slot is told when the slot had no address,
#: so there was nothing to move into a named endpoint (ADR-022).
_RETIRED_SLOT = Text(
    "“Self-hosted / OpenAI-compatible” is now a named endpoint. Add your server under "
    "Tools → Omnia → AI → Settings → 🔑 Keys → Add endpoint, then choose it for "
    "this field or as the Default model.",
    "“Self-hosted / OpenAI-compatible” giờ là một endpoint có tên. Hãy thêm server của bạn "
    "trong Tools → Omnia → AI → Cài đặt → 🔑 Key → Thêm endpoint, rồi chọn nó cho "
    "field này hoặc làm model mặc định.",
)


class ProviderConfigs:
    """The provider settings — read fresh from a repo, or a snapshot — flattened per kind.

    The LLM config is per-provider: the active ``[llm.<provider>]`` subsection flattened into the
    dict the registry expects (``text_model`` → ``model``). ``google_cloud`` TTS reuses the
    Google auth under ``[llm.gemini_vertex]``, so that is bridged in. One of the user's own
    endpoints is a configured instance of ``openai_compatible`` for every kind it serves.

    Args:
        repo: A ConfigRepository-like object exposing ``llm_settings()`` / ``tts_settings()``
            (and optionally ``stt_settings()``). When given, settings are read FRESH on every
            access, so a live config change is picked up without an Anki restart. Typed ``Any``
            to avoid a hard import cycle with ``omnia.core.components.config``.
        llm_static: The LLM settings snapshot, used only when ``repo`` is None (the dialog
            one-shot hubs and tests).
        tts_static: The TTS settings snapshot, likewise.
    """

    def __init__(
        self,
        repo: Any = None,
        llm_static: Optional[LLMSettings] = None,
        tts_static: Optional[TTSSettings] = None,
    ) -> None:
        self._repo = repo
        self.llm_static = llm_static
        self.tts_static = tts_static

    @property
    def repo(self) -> Any:
        """The repo settings are read from (None for a snapshot)."""
        return self._repo

    @property
    def llm_settings(self) -> Optional[LLMSettings]:
        """The current LLM settings — read FRESH from the repo when one was injected.

        With a ``config`` repo, returns its latest ``llm_settings()`` (a new object after each
        reload) so a live edit is seen without a restart; otherwise the constructor snapshot. All
        internal reads go through this property, so they transparently pick up the fresh object.
        """
        if self._repo is not None:
            # ``_repo`` is Any (loosely typed to avoid an import cycle); the repo contract is
            # that ``llm_settings()`` returns LLMSettings.
            return cast("LLMSettings", self._repo.llm_settings())
        return self.llm_static

    @property
    def tts_settings(self) -> Optional[TTSSettings]:
        """The current TTS settings — read FRESH from the repo when one was injected.

        See :attr:`llm_settings`; same fresh-vs-snapshot rule for the TTS side.
        """
        if self._repo is not None:
            # See :attr:`llm_settings`: ``_repo`` is Any; the repo returns TTSSettings here.
            return cast("TTSSettings", self._repo.tts_settings())
        return self.tts_static

    def stt_settings(self) -> Optional[STTSettings]:
        """The STT settings, read fresh from the repo (None for a snapshot hub without them).

        A snapshot hub predates the STT kind and is only built by Smart Notes dialogs, which
        never transcribe; it therefore has no STT snapshot and builds from defaults.
        """
        if self._repo is None or not hasattr(self._repo, "stt_settings"):
            return None
        return cast("STTSettings", self._repo.stt_settings())

    def embeddings_settings(self) -> Optional[EmbeddingSettings]:
        """The sentence-vectors settings (ADR-071), or None for a snapshot hub without them."""
        if self._repo is None or not hasattr(self._repo, "embeddings_settings"):
            return None
        return cast("EmbeddingSettings", self._repo.embeddings_settings())

    def llm_config(self, provider: str = "") -> dict[str, Any]:
        """Flatten the active (or named ``provider``) ``[llm.<provider>]`` subsection.

        Maps ``text_model`` → ``model`` for the registry; ``image_model`` passes through.
        ``provider`` selects a non-active subsection (a per-rule override); empty = the
        configured active provider.
        """
        settings = self.llm_settings
        if settings is None:
            return {"provider": provider} if provider else {}
        # Imported here, not at module scope: ``core.components.config.models`` imports from
        # ``core.intelligence.providers.tts`` for its own defaults, so a top-level import the
        # other way closes the cycle and neither module loads.
        from omnia.core.components.config.models import (
            LEGACY_ENDPOINT_PROVIDER,
            custom_provider_label,
        )

        # The retired slot's id first becomes the endpoint it moved to (ADR-022), so a field
        # that pinned it builds that endpoint — or, once it is removed, reports it unknown.
        name = settings.canonical_provider(provider or settings.provider)
        # One of the user's own endpoints is a CONFIGURED INSTANCE of openai_compatible, not a
        # provider type of its own: the registry is asked for the class that speaks the
        # protocol, while the name only selects whose URL and key to speak it with. That is
        # what lets any number of them exist without a class, a registration or a code change.
        label = custom_provider_label(name)
        active = settings.subsection(name)
        if (
            name == LEGACY_ENDPOINT_PROVIDER
            and not str(getattr(active, "base_url", "") or "").strip()
        ):
            # Never moved, because it never had an address: nothing is configured behind the
            # id, and "requires an api_key" would send the user looking for a card that no
            # longer exists.
            raise ProviderError(_RETIRED_SLOT)
        # Only rewritten when the endpoint still EXISTS. A Smart Notes field can pin
        # `custom:gpu` in the collection, and deleting the endpoint cannot reach into every
        # note type that named it — so the name outlives the config. Rewritten unconditionally,
        # it reached `openai_compatible` with no base URL and no key, and the user was told
        # their API key was missing. Left alone, it reaches the registry as an unknown name and
        # says so, which is the thing that actually happened.
        known = label and isinstance(active, BaseModel)
        config: dict[str, Any] = {"provider": "openai_compatible" if known else name}
        if isinstance(active, BaseModel):
            data = active.dict()
            # The registry/providers use ``model`` for the chat model; settings use text_model.
            # ``image_model`` passes through unchanged so generate_image can target it.
            data["model"] = data.pop("text_model", "")
            config.update(data)
        return config

    def vertex_auth(self) -> dict[str, Any]:
        """The Google service-account auth from ``[llm.gemini_vertex]`` (for google_cloud TTS)."""
        if self.llm_settings is None:
            return {}
        return self.llm_settings.gemini_vertex.google_auth()

    #: 0.5 local engines, deleted in 0.6 (§5.1): a choice naming one is translated (§5.4).
    _LEGACY_TTS_ENGINES = ("piper", "kokoro", "viettts")

    def is_legacy_tts(self, name: str) -> bool:
        """Whether ``name`` is a deleted 0.5 engine this config can translate (§5.4)."""
        return name in self._LEGACY_TTS_ENGINES and self._repo is not None

    def tts_config(self, provider: str = "", *, voice: str = "") -> dict[str, Any]:
        """Flatten the active (or named ``provider``) ``[tts.<provider>]`` subsection.

        ``provider`` selects a non-active subsection (e.g. an Auto-detect voice's provider, or a
        per-field override); empty = the configured active provider. One of the user's own
        endpoints (``custom:<label>``) is built as :class:`~omnia.core.intelligence.providers.infer.tts.
        InferTTSProvider` from its card's ``tts_model``/``tts_mode`` (:meth:`endpoint_tts_config`,
        ADR-071) — as Omnia's default, from ``[tts]``'s own ``endpoint_model``/``endpoint_mode``/
        ``endpoint_voice`` (Provider → Model → Voice) where it names a model; a deleted 0.5 local
        engine (``piper``/``kokoro``/``viettts``) is translated first
        (:meth:`_legacy_tts_config`, §5.4). Keeps the google_cloud vertex-auth bridge for
        whichever provider is google_cloud. ``voice`` is the caller's voice, which only a
        deleted engine's translation reads (a piper voice is a model of its own).
        """
        from omnia.core.components.config.models import custom_provider_label

        settings = self.tts_settings
        if settings is None:
            return {"provider": provider} if provider else {}
        name = provider or settings.provider
        if self.is_legacy_tts(name):
            return self._legacy_tts_config(name, voice)
        config: dict[str, Any]
        if custom_provider_label(name):
            config = self.endpoint_tts_config(name)
            if name == settings.provider:
                # Omnia's default is this endpoint: its model (in its mode) and its voice,
                # when a call names none.
                if settings.endpoint_model:
                    config["model"] = settings.endpoint_model
                    config["mode"] = settings.endpoint_mode
                if settings.endpoint_voice:
                    config["voice"] = settings.endpoint_voice
            return config
        config = {"provider": name}
        sub = getattr(settings, name, None)
        if isinstance(sub, BaseModel):
            config.update(sub.dict())
        # google_cloud authenticates with the same Google service account as gemini_vertex.
        if name == "google_cloud":
            config = {**self.vertex_auth(), **config}
        return config

    def sound_source(
        self, name: str, *, model: str = "", voice: str = ""
    ) -> SoundSource:
        """What a call to TTS provider ``name`` is counted under: the configured provider, the
        model that speaks (``model``, else the configured one) and the configured voice.

        Read from the config the provider is built from, so the usage table lists what the
        recorder writes. A deleted 0.5 engine is the endpoint that speaks for it now; ``voice``
        is only read for one (:meth:`tts_config`). ``model`` is dropped for a provider that has
        none to choose (Edge TTS): a field may still hold another provider's.

        Raises:
            ProviderError: When a deleted engine has no endpoint to speak for it.
        """
        from omnia.core.components.config.models import custom_provider_label
        from omnia.core.intelligence.providers.infer.legacy_choices import (
            LegacyChoiceTranslator,
        )

        config = self.tts_config(name, voice=voice)
        has_models = "model" in config or bool(custom_provider_label(name))
        provider = name
        if self.is_legacy_tts(name):
            translator = LegacyChoiceTranslator(self._repo)
            if translator.remote_tts_config(name, voice) is None:
                asked = AIChoice(name, voice if name == "piper" else "")
                provider = translator.tts(asked).provider
        fixed = str(config.get("fixed_voice", "") or "")
        return SoundSource(
            provider,
            (model if has_models else "") or str(config.get("model", "") or ""),
            fixed or str(config.get("voice", "") or ""),
            one_voice=bool(fixed),
        )

    def _legacy_tts_config(self, name: str, voice: str = "") -> dict[str, Any]:
        """``piper``/``kokoro``/``viettts`` → the local endpoint's 0.6 model (D2, §5.4).

        The translated model and mode WIN over whatever the endpoint's card holds for its own
        Sound model: the choice names the engine, and the card's model is another one (Vietnamese
        text must never reach an English voice model). The voice is carried through:
        ``voice`` (the caller's) else the old ``[tts.<engine>].voice``; a piper voice is a model
        of its own in omnia-infer (``piper-<voice>``), so it speaks with that model's one voice,
        ``default``, whatever the caller passes; viet-tts's voices went with it, so the model that
        speaks Vietnamese now uses its own default.

        A remote Kokoro or viet-tts server (``[tts.kokoro].base_url`` / ``[tts.viettts].
        base_url`` set to the learner's own address) is the one case the translation leaves
        OUTSIDE omnia-infer; :class:`~omnia.core.intelligence.providers.infer.legacy_choices.
        LegacyChoiceTranslator` owns deciding that (:meth:`~.LegacyChoiceTranslator.
        remote_tts_config`), so this reads straight through it rather than re-reading the
        raw section itself.
        """
        from omnia.core.intelligence.providers.infer.legacy_choices import (
            LegacyChoiceTranslator,
        )
        from omnia.core.intelligence.providers.presets import AIChoice

        translator = LegacyChoiceTranslator(self._repo)
        remote = translator.remote_tts_config(name, voice)
        if remote is not None:
            return remote
        raw = self._raw_tts(name)
        saved_voice = str(raw.get("voice", "") or "")
        # A piper voice is what decides its model; the other engines' model is fixed.
        translated = translator.tts(AIChoice(name, voice if name == "piper" else ""))
        if translated.provider == name:
            # Nothing to translate it to (a hand-edited piper .onnx path): left for the
            # registry to report, so the learner picks a voice once (§5.4).
            return {"provider": name}
        config = self.endpoint_tts_config(translated.provider)
        config["model"] = translated.model
        config["mode"] = translated.mode
        if name == "piper":
            config["fixed_voice"] = "default"
        elif name == "viettts":
            config["voice"] = ""
        else:
            config["voice"] = voice or saved_voice
        return config

    def _raw_tts(self, provider: str) -> dict[str, Any]:
        """The OLD, untyped ``[tts.<provider>]`` table (its settings model is gone, §5.1)."""
        section = self._repo.raw_section("tts") if self._repo is not None else {}
        sub = section.get(provider, {}) if isinstance(section, dict) else {}
        return sub if isinstance(sub, dict) else {}

    def _endpoint_config(
        self,
        provider: str,
        *,
        protocol: str,
        model_key: str,
        mode_key: str = "",
        no_model_marker: bool = False,
    ) -> dict[str, Any]:
        """One endpoint of the user's own, flattened for ``protocol`` (ADR-071).

        ``model_key``/``mode_key`` name this kind's own fields on the card (its Sentence
        vectors or Speech recognition row in 🔑 Keys, say): the ``mode`` entry is what each
        request names in its ``X-Omnia-Mode`` header. With no model picked,
        ``no_model_marker`` adds ``endpoint_without_model`` rather than leaving ``model``
        unset (speech-to-text's own rule: the protocol's default, ``whisper-1``, is never a
        model a server of the learner's own actually serves). An endpoint that no longer
        exists is left as its own name, for the registry to report unknown (the same rule
        :meth:`llm_config` keeps for a removed endpoint).
        """
        settings = self.llm_settings
        sub = settings.subsection(provider) if settings is not None else None
        if not isinstance(sub, BaseModel):
            return {"provider": provider}
        data = sub.dict()
        config: dict[str, Any] = {
            "provider": protocol,
            "base_url": str(data.get("base_url") or ""),
            # A server of the user's own may check no key; the protocol still sends one.
            "api_key": str(data.get("api_key") or "none"),
            "runtime": str(data.get("runtime") or ""),
        }
        if mode_key:
            config["mode"] = str(data.get(mode_key) or "")
        if data.get(model_key):
            config["model"] = str(data[model_key])
        elif no_model_marker:
            config["endpoint_without_model"] = True
        return config

    def endpoint_tts_config(self, provider: str) -> dict[str, Any]:
        """An endpoint of the user's own as an ``infer`` TTS config (ADR-071).

        Its model is the endpoint's own ``tts_model`` (chosen on its card in Keys — picking it
        there is what made the server fetch and load it); its ``mode`` the card's ``tts_mode``.
        """
        return self._endpoint_config(
            provider, protocol="infer", model_key="tts_model", mode_key="tts_mode"
        )

    def embeddings_default(self) -> AIChoice:
        """Omnia's default for sentence embedding, resolved: the endpoint, model and mode.

        There is no shipped embeddings provider (D2): the only ``provider`` ``[embeddings]`` can
        name is one of the user's own endpoints; with none named, THIS computer's omnia-infer
        endpoint when the learner has added one. Its model and mode are ``[embeddings]``'s own,
        else the endpoint card's Sentence embedding row (:meth:`endpoint_embedding_config`); no
        model is ever assumed. The blank choice when there is no endpoint to ask.
        """
        settings = self.embeddings_settings()
        provider = settings.provider if settings is not None else ""
        if not provider and self._repo is not None:
            from omnia.core.intelligence.providers.infer.legacy_choices import (
                LegacyChoiceTranslator,
            )

            provider = LegacyChoiceTranslator(self._repo).local_endpoint()
        if not provider:
            return AIChoice()
        card = self.endpoint_embedding_config(provider)
        model, mode = str(card.get("model", "")), str(card.get("mode", ""))
        if settings is not None and settings.provider:
            model = settings.model or model
            mode = settings.mode or mode
        return AIChoice(provider, model, mode)

    def embeddings_config(self, choice: Optional[AIChoice] = None) -> dict[str, Any]:
        """A sentence-embedding choice as an ``infer`` config, or ``{}`` with no endpoint to ask.

        ``choice`` is a feature's own (ADR-034): its endpoint, and its model with that model's
        own mode (never the card's mode, which goes with the card's model). Without one naming
        an endpoint, Omnia's default (:meth:`embeddings_default`).
        """
        chosen = (
            choice
            if choice is not None and choice.provider
            else self.embeddings_default()
        )
        if not chosen.provider:
            return {}
        config = self.endpoint_embedding_config(chosen.provider)
        if chosen.model:
            config["model"] = chosen.model
            config["mode"] = chosen.mode
        return config

    def endpoint_embedding_config(self, provider: str) -> dict[str, Any]:
        """An endpoint of the user's own as an ``infer`` sentence-vectors config (ADR-071).

        Its model is the card's ``embedding_model`` (its Sentence embedding row in 🔑 Keys), its
        mode the card's ``embedding_mode``.
        """
        return self._endpoint_config(
            provider,
            protocol="infer",
            model_key="embedding_model",
            mode_key="embedding_mode",
        )

    def ocr_config(self) -> dict[str, Any]:
        """The endpoint that reads text in pictures as an ``infer`` config, or ``{}`` for none
        (its Text-in-pictures row in 🔑 Keys, ADR-148)."""
        chosen = [c for _, c in self._endpoints_of("ocr") if c.get("model")]
        return chosen[0] if chosen else {}

    def vad_default(self) -> AIChoice:
        """The voice-activity model a feature listens with by default (ADR-149): the first
        endpoint, this computer's omnia-infer before any other, whose card names one (its
        Voice-activity row in 🔑 Keys); else this computer's omnia-infer with no model named,
        for its first installed one. The blank choice when there is neither."""
        found = self._endpoints_of("vad")
        for name, config in found:
            if config.get("model"):
                return AIChoice(name, str(config["model"]), str(config.get("mode", "")))
        here = [name for name, config in found if self._served_here(config)]
        return AIChoice(here[0]) if here else AIChoice()

    def vad_config(self, choice: Optional[AIChoice] = None) -> dict[str, Any]:
        """A voice-activity ``choice`` (blank: :meth:`vad_default`) as an ``infer`` config, or
        ``{}`` with no endpoint to ask. ``served_here`` says whether it is this computer's.
        """
        if choice is None or not choice.provider:
            choice = self.vad_default()
        if not choice.provider:
            return {}
        config = self._endpoint_config(
            choice.provider,
            protocol="infer",
            model_key="vad_model",
            mode_key="vad_mode",
        )
        if choice.model:
            config.update(model=choice.model, mode=choice.mode)
        config["served_here"] = self._served_here(config)
        return config

    def _endpoints_of(self, kind: str) -> list[tuple[str, dict[str, Any]]]:
        """Every endpoint as ``(id, infer config)`` with its card's model of ``kind`` (``ocr``,
        ``vad``), this computer's omnia-infer first."""
        settings = self.llm_settings
        if settings is None:
            return []
        found = [
            (
                name,
                self._endpoint_config(
                    name,
                    protocol="infer",
                    model_key=f"{kind}_model",
                    mode_key=f"{kind}_mode",
                ),
            )
            for name in settings.custom_providers()
        ]
        return sorted(found, key=lambda item: not self._served_here(item[1]))

    @staticmethod
    def _served_here(config: dict[str, Any]) -> bool:
        """Whether a runtime Omnia manages on this computer serves a flattened endpoint."""
        from omnia.core.system.native_runtimes.wakers import endpoint_waker

        return (
            endpoint_waker(
                str(config.get("runtime", "") or ""),
                str(config.get("base_url", "") or ""),
            )
            is not None
        )

    def stt_config(self, provider: str = "") -> dict[str, Any]:
        """Flatten the active (or named ``provider``) ``[stt.<provider>]`` subsection.

        One of the user's own endpoints (``custom:<label>``) is asked with its address and key
        from ``[llm.custom.<label>]``: an OpenAI-compatible server may serve
        ``/audio/transcriptions`` beside its chat models (omnia-infer does), so it needs no
        speech section of its own. Named or not, the endpoint that IS Omnia's default speech
        provider reads Omnia's default speech model (:meth:`_with_default_speech_model`).
        """
        from omnia.core.components.config.models import custom_provider_label

        settings = self.stt_settings()
        if custom_provider_label(provider):
            return self._with_default_speech_model(
                self.endpoint_stt_config(provider), provider, settings
            )
        if settings is None:
            return {"provider": provider} if provider else {}
        name = provider or settings.provider
        if custom_provider_label(name):
            return self._with_default_speech_model(
                self.endpoint_stt_config(name), name, settings
            )
        config: dict[str, Any] = {"provider": name}
        sub = getattr(settings, name, None)
        if isinstance(sub, BaseModel):
            config.update(sub.dict())
        return config

    def _with_default_speech_model(
        self, endpoint: dict[str, Any], name: str, settings: Any
    ) -> dict[str, Any]:
        """``endpoint``'s config with Omnia's default speech model, when it is that endpoint.

        Omnia's default speech provider may be an endpoint, its model (and mode) kept beside
        the choice in ``[stt]`` (AI settings → Speech). That model is what endpoint ``name``
        reads whenever ``name`` is that default, whether it was named (a pin of the endpoint
        alone, the Pronunciation check's re-check) or not: the two must not disagree, or a
        transcript is shown beside "no speech model chosen". Another endpoint keeps its card's
        model, and with none still says so.
        """
        if settings is None or not settings.endpoint_model:
            return endpoint
        if str(settings.provider or "") != name:
            return endpoint
        endpoint["model"] = settings.endpoint_model
        endpoint["mode"] = settings.endpoint_mode
        endpoint.pop("endpoint_without_model", None)
        return endpoint

    def endpoint_stt_config(self, provider: str) -> dict[str, Any]:
        """An endpoint of the user's own as an OpenAI-compatible speech-to-text config.

        Its model is the endpoint's ``stt_model`` and its mode the card's ``stt_mode`` (a pin's
        model and mode win, in :meth:`stt`); its ``runtime`` makes :meth:`stt` wake the local
        server first.
        """
        return self._endpoint_config(
            provider,
            protocol="openai_compatible",
            model_key="stt_model",
            mode_key="stt_mode",
            no_model_marker=True,
        )

    def llm_provider_id(self, provider: str = "") -> str:
        """The configured id ``provider`` (empty: the active one) resolves to: an endpoint's own
        ``custom:<label>``, also when the retired slot or a former label names it."""
        settings = self.llm_settings
        if settings is None:
            return provider
        return str(settings.canonical_provider(provider or settings.provider))

    def active_llm_name(self) -> str:
        """The configured active LLM provider name (empty when there are no settings)."""
        settings = self.llm_settings
        return str(settings.provider) if settings is not None else ""

    def active_tts_name(self) -> str:
        """The configured active TTS provider name (empty when there are no settings)."""
        settings = self.tts_settings
        return str(settings.provider) if settings is not None else ""
