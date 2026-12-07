"""The settings a hub reads, and the flat config each provider kind is built from."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Optional, cast

from pydantic import BaseModel

from omnia.core.i18n import Text
from omnia.core.providers.errors import ProviderError

if TYPE_CHECKING:
    from omnia.core.config.models import (
        EmbeddingSettings,
        LLMSettings,
        STTSettings,
        TTSSettings,
    )

#: ``[tts.viettts].base_url``'s pre-0.6 default (the deleted ``VietTTSSettings.base_url``,
#: §5.1): every section saved while that model still existed carries this value whether the
#: learner ever touched it or not, so — unlike kokoro, whose default is empty — it alone is
#: never a signal of a learner's own remote server (§5.4).
_VIETTTS_LOCAL_DEFAULT = "http://localhost:8298/v1"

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
            to avoid a hard import cycle with ``omnia.core.config``.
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
        # Imported here, not at module scope: ``core.config.models`` imports from
        # ``core.providers.tts`` for its own defaults, so a top-level import the other way
        # closes the cycle and neither module loads.
        from omnia.core.config.models import (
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
        endpoints (``custom:<label>``) is built as :class:`~omnia.core.providers.infer.tts.
        InferTTSProvider` from its card's ``tts_model``/``tts_mode`` (:meth:`endpoint_tts_config`,
        ADR-071); a deleted 0.5 local engine (``piper``/``kokoro``/``viettts``) is translated
        first (:meth:`_legacy_tts_config`, §5.4). Keeps the google_cloud vertex-auth bridge for
        whichever provider is google_cloud. ``voice`` is the caller's voice, which only a
        deleted engine's translation reads (a piper voice is a model of its own).
        """
        from omnia.core.config.models import custom_provider_label

        settings = self.tts_settings
        if settings is None:
            return {"provider": provider} if provider else {}
        name = provider or settings.provider
        if self.is_legacy_tts(name):
            return self._legacy_tts_config(name, voice)
        if custom_provider_label(name):
            config = self.endpoint_tts_config(name)
            if name == settings.provider and settings.endpoint_voice:
                # Omnia's default is this endpoint: its voice, when a call names none.
                config["voice"] = settings.endpoint_voice
            return config
        config: dict[str, Any] = {"provider": name}
        sub = getattr(settings, name, None)
        if isinstance(sub, BaseModel):
            config.update(sub.dict())
        # google_cloud authenticates with the same Google service account as gemini_vertex.
        if name == "google_cloud":
            config = {**self.vertex_auth(), **config}
        return config

    def _legacy_tts_config(self, name: str, voice: str = "") -> dict[str, Any]:
        """``piper``/``kokoro``/``viettts`` → the local endpoint's 0.6 model (D2, §5.4).

        The translated model and mode WIN over whatever the endpoint's card holds for its own
        Sound model: the choice names the engine, and the card's model is another one (Vietnamese
        text must never reach an English voice model). The voice is carried through:
        ``voice`` (the caller's) else the old ``[tts.<engine>].voice``; a piper voice is a model
        of its own in omnia-infer (``piper-<voice>``), so it speaks with that model's one voice,
        ``default``, whatever the caller passes.

        A remote Kokoro or viet-tts server (``[tts.kokoro].base_url`` / ``[tts.viettts].
        base_url`` set to the learner's own address) is the case the translation leaves
        OUTSIDE omnia-infer: it was never the managed runtime's, so it stays an ordinary
        ``openai_compatible`` endpoint, read straight from its old fields. ``viettts``'s old
        default (``http://localhost:8298/v1``, :data:`_VIETTTS_LOCAL_DEFAULT`) does not count
        as "the learner's own": unlike kokoro's empty default, every untouched/synced section
        already carries it, so treating it as remote would misroute every learner who never
        pointed viet-tts anywhere else.
        """
        from omnia.core.providers.infer.legacy_choices import LegacyChoiceTranslator
        from omnia.core.providers.presets import AIChoice

        raw = self._raw_tts(name)
        saved_voice = str(raw.get("voice", "") or "")
        base_url = str(raw.get("base_url", "") or "")
        if name == "kokoro" and base_url:
            return {
                "provider": "openai_compatible",
                "base_url": base_url,
                "model": "kokoro",
                "voice": voice or saved_voice,
            }
        if name == "viettts" and base_url and base_url != _VIETTTS_LOCAL_DEFAULT:
            return {
                "provider": "openai_compatible",
                "base_url": base_url,
                "model": str(raw.get("model", "") or "tts-1"),
                "voice": voice or saved_voice,
            }
        # A piper voice is what decides its model; the other engines' model is fixed.
        translated = LegacyChoiceTranslator(self._repo).tts(
            AIChoice(name, voice if name == "piper" else "")
        )
        if translated.provider == name:
            # Nothing to translate it to (a hand-edited piper .onnx path): left for the
            # registry to report, so the learner picks a voice once (§5.4).
            return {"provider": name}
        config = self.endpoint_tts_config(translated.provider)
        config["model"] = translated.model
        config["mode"] = translated.mode
        if name == "piper":
            config["fixed_voice"] = "default"
        else:
            config["voice"] = voice or saved_voice
        return config

    def _raw_tts(self, provider: str) -> dict[str, Any]:
        """The OLD, untyped ``[tts.<provider>]`` table (its settings model is gone, §5.1)."""
        section = self._repo.raw_section("tts") if self._repo is not None else {}
        sub = section.get(provider, {}) if isinstance(section, dict) else {}
        return sub if isinstance(sub, dict) else {}

    def endpoint_tts_config(self, provider: str) -> dict[str, Any]:
        """An endpoint of the user's own as an ``infer`` TTS config (ADR-071).

        Its model is the endpoint's own ``tts_model`` (chosen on its card in Keys — picking it
        there is what made the server fetch and load it); its ``mode`` the card's ``tts_mode``.
        An endpoint that no longer exists is left as its own name, read the same way
        :meth:`llm_config` leaves a removed endpoint's id for the registry to report unknown.
        """
        settings = self.llm_settings
        sub = settings.subsection(provider) if settings is not None else None
        if not isinstance(sub, BaseModel):
            return {"provider": provider}
        data = sub.dict()
        config: dict[str, Any] = {
            "provider": "infer",
            "base_url": str(data.get("base_url") or ""),
            # A server of the user's own may check no key; the protocol still sends one.
            "api_key": str(data.get("api_key") or "none"),
            "runtime": str(data.get("runtime") or ""),
            "mode": str(data.get("tts_mode") or ""),
        }
        if data.get("tts_model"):
            config["model"] = str(data["tts_model"])
        return config

    def embeddings_config(self) -> dict[str, Any]:
        """``[embeddings]`` as an ``infer`` config, or ``{}`` with no endpoint to ask.

        There is no shipped embeddings provider (D2): the only ``provider`` ``[embeddings]`` can
        name is one of the user's own endpoints; with none named, THIS computer's omnia-infer
        endpoint when the learner has added one. Its model and mode are ``[embeddings]``'s own,
        else the endpoint card's Sentence vectors row (:meth:`endpoint_embedding_config`); no
        model is ever assumed, so an endpoint with nothing picked says so on first use.
        """
        settings = self.embeddings_settings()
        provider = settings.provider if settings is not None else ""
        if not provider and self._repo is not None:
            from omnia.core.providers.infer.legacy_choices import LegacyChoiceTranslator

            provider = LegacyChoiceTranslator(self._repo).local_endpoint()
        if not provider:
            return {}
        config = self.endpoint_embedding_config(provider)
        if settings is not None and settings.provider:
            if settings.model:
                config["model"] = settings.model
            if settings.mode:
                config["mode"] = settings.mode
        return config

    def endpoint_embedding_config(self, provider: str) -> dict[str, Any]:
        """An endpoint of the user's own as an ``infer`` sentence-vectors config (ADR-071).

        Its model is the card's ``embedding_model`` (its Sentence vectors row in 🔑 Keys), its
        mode the card's ``embedding_mode``. An endpoint that no longer exists is left as its own
        name, as :meth:`endpoint_tts_config` leaves one.
        """
        settings = self.llm_settings
        sub = settings.subsection(provider) if settings is not None else None
        if not isinstance(sub, BaseModel):
            return {"provider": provider}
        data = sub.dict()
        config: dict[str, Any] = {
            "provider": "infer",
            "base_url": str(data.get("base_url") or ""),
            "api_key": str(data.get("api_key") or "none"),
            "runtime": str(data.get("runtime") or ""),
            "mode": str(data.get("embedding_mode") or ""),
        }
        if data.get("embedding_model"):
            config["model"] = str(data["embedding_model"])
        return config

    def stt_config(self, provider: str = "") -> dict[str, Any]:
        """Flatten the active (or named ``provider``) ``[stt.<provider>]`` subsection.

        One of the user's own endpoints (``custom:<label>``) is asked with its address and key
        from ``[llm.custom.<label>]``: an OpenAI-compatible server may serve
        ``/audio/transcriptions`` beside its chat models (omnia-infer does), so it needs no
        speech section of its own.
        """
        from omnia.core.config.models import custom_provider_label

        if custom_provider_label(provider):
            return self.endpoint_stt_config(provider)
        settings = self.stt_settings()
        if settings is None:
            return {"provider": provider} if provider else {}
        name = provider or settings.provider
        if custom_provider_label(name):
            # Omnia's default is an endpoint: its model is kept beside the choice.
            endpoint = self.endpoint_stt_config(name)
            if settings.endpoint_model:
                endpoint["model"] = settings.endpoint_model
                endpoint.pop("endpoint_without_model", None)
            return endpoint
        config: dict[str, Any] = {"provider": name}
        sub = getattr(settings, name, None)
        if isinstance(sub, BaseModel):
            config.update(sub.dict())
        return config

    def endpoint_stt_config(self, provider: str) -> dict[str, Any]:
        """An endpoint of the user's own as an OpenAI-compatible speech-to-text config.

        Its model is the endpoint's ``stt_model`` (a pin's model wins, in :meth:`stt`); its
        ``runtime`` makes :meth:`stt` wake the local server first. An endpoint that no longer
        exists is left as its own name, which the registry reports as unknown (the same rule
        :meth:`llm_config` keeps for a removed endpoint).
        """
        settings = self.llm_settings
        sub = settings.subsection(provider) if settings is not None else None
        if not isinstance(sub, BaseModel):
            return {"provider": provider}
        data = sub.dict()
        config: dict[str, Any] = {
            "provider": "openai_compatible",
            "base_url": str(data.get("base_url") or ""),
            # A server of the user's own may check no key; the protocol still sends one.
            "api_key": str(data.get("api_key") or "none"),
            "runtime": str(data.get("runtime") or ""),
        }
        if data.get("stt_model"):
            config["model"] = str(data["stt_model"])
        else:
            config["endpoint_without_model"] = True
        return config

    def active_llm_name(self) -> str:
        """The configured active LLM provider name (empty when there are no settings)."""
        settings = self.llm_settings
        return str(settings.provider) if settings is not None else ""

    def active_tts_name(self) -> str:
        """The configured active TTS provider name (empty when there are no settings)."""
        settings = self.tts_settings
        return str(settings.provider) if settings is not None else ""
