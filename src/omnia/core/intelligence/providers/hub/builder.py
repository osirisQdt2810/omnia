"""The provider hub: builds the configured LLM/TTS/STT providers, and caches them.

:class:`ProviderHub` is handed to plugins via the ``PluginContext`` (each plugin gets a view of
the one hub, :meth:`ProviderHub.for_plugin`). What it builds from comes from
:class:`~.provider_configs.ProviderConfigs`; what it has built is kept in a
:class:`~.cache.ProviderCache` every view shares.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, Optional, cast

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.endpoints.waking import RuntimeWakingLLMProvider
from omnia.core.intelligence.providers.endpoints.waking.stt import (
    RuntimeWakingSTTProvider,
)
from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.hub.auto_voice import AutoVoiceMap
from omnia.core.intelligence.providers.hub.cache import ProviderCache
from omnia.core.intelligence.providers.hub.provider_configs import ProviderConfigs
from omnia.core.intelligence.providers.hub.usage import (
    RecordingLLMProvider,
    RecordingTTSProvider,
    UsageRecorder,
    default_recorder,
)
from omnia.core.intelligence.providers.llm import LLMProvider, create_llm_provider
from omnia.core.intelligence.providers.presets import AUTO_VOICES, AIChoice, AIPreset
from omnia.core.intelligence.providers.stt import (
    StreamingSTTProvider,
    STTProvider,
    create_stt_provider,
)
from omnia.core.intelligence.providers.translate import (
    TRANSLATION_REGISTRY,
    LanguageModelTranslator,
    TranslationProvider,
    create_translator,
)
from omnia.core.intelligence.providers.tts import TTSProvider, create_tts_provider
from omnia.core.intelligence.providers.tts import speed as tts_speed_module
from omnia.core.intelligence.providers.tts.speed import NORMAL as TTS_NORMAL_SPEED
from omnia.core.language.i18n import Text
from omnia.core.system.native_runtimes.wakers import RuntimeWaker, endpoint_waker

if TYPE_CHECKING:
    from omnia.core.components.config.models import LLMSettings, TTSSettings
    from omnia.core.intelligence.providers.base import Embedder
    from omnia.core.intelligence.providers.infer.hearing import (
        InferScorer,
        InferSoundAlikes,
    )
    from omnia.core.intelligence.providers.infer.ocr import InferPageReader
    from omnia.core.intelligence.providers.infer.voice_activity import (
        InferSpeechDetector,
    )
    from omnia.core.system.network.transport import HttpClient

_logger = get_logger("providers")

#: What a transcription through one of the user's endpoints is told when neither the endpoint
#: nor the choice names a speech model (omnia-infer installs with none).
_NO_SPEECH_PROVIDER = Text(
    "No speech recognition is chosen yet: pick one in AI settings → Speech.",
    "Chưa chọn nhận dạng giọng nói: hãy chọn trong Cài đặt AI → Giọng nói.",
)
_NO_ENDPOINT_SPEECH_MODEL = Text(
    "This endpoint has no speech model chosen: pick one in AI settings → 🔑 Keys → its card → "
    "Speech model (or choose its model where this feature's model is chosen).",
    "Endpoint này chưa chọn model giọng nói: hãy chọn trong Cài đặt AI → 🔑 Key → thẻ của nó → "
    "Model giọng nói (hoặc chọn model của nó ở chỗ chọn model của tính năng này).",
)


class ProviderHub:
    """Config-aware factory passed to plugins; builds the configured LLM/TTS providers.

    Constructed from the typed provider settings + an injected HTTP client (DIP — features
    depend on this hub, not on a concrete SDK). The LLM config is per-provider: the hub picks
    the active ``[llm.<provider>]`` subsection and flattens it into the dict the registry
    expects (``text_model`` → ``model``). ``google_cloud`` TTS reuses the Google auth that
    lives under ``[llm.gemini_vertex]``, so the hub bridges those fields in.

    Each plugin is handed a VIEW of the one hub (:meth:`for_plugin`): the same settings, HTTP
    client, usage recorder and provider cache, plus the plugin's id. A view's calls that pin
    neither a provider nor a model follow that plugin's AI preset before Omnia's default
    (ADR-034); an unscoped hub — the AI settings window's own — only ever knows the default.
    """

    def __init__(
        self,
        llm_settings: Optional[LLMSettings] = None,
        tts_settings: Optional[TTSSettings] = None,
        http: Optional[HttpClient] = None,
        recorder: Optional[UsageRecorder] = None,
        *,
        config: Any = None,
        scope: str = "",
        cache: Optional[ProviderCache] = None,
    ) -> None:
        # ``config`` is a ConfigRepository-like object exposing ``llm_settings()`` /
        # ``tts_settings()``. When given, the hub reads settings FRESH on every access, so a live
        # config change (e.g. an Auto-detect voice edit) is picked up without an Anki restart. The
        # positional ``llm_settings``/``tts_settings`` snapshots stay for the dialog one-shot hubs
        # and tests and are used only when ``config`` is None. Typed ``Any`` to avoid a hard import
        # cycle with omnia.core.components.config.
        self._configs = ProviderConfigs(config, llm_settings, tts_settings)
        self._http = http
        # Every built provider is wrapped so each generation records usage (calls + rough
        # char counts) for the Account dialog. Defaults to the process-wide recorder set at
        # bootstrap (a no-op until then).
        self._recorder = recorder if recorder is not None else default_recorder()
        # The built providers (the recording wrapper included, so it is reused too). Repeated
        # rules reuse one instance instead of rebuilding it for every note, and every view of
        # this hub shares them; see ProviderCache.
        self._cache = cache if cache is not None else ProviderCache()
        # The plugin this hub serves ("" for none): whose AI preset an unpinned call follows.
        self._scope = scope

    def for_plugin(self, plugin_id: str) -> ProviderHub:
        """This hub as ``plugin_id`` sees it: an unpinned call follows that plugin's AI preset.

        Everything else is shared — settings, HTTP client, usage recorder and the provider
        cache — so a provider two plugins resolve to is built once, and a live config change
        reaches every view.
        """
        return ProviderHub(
            self._configs.llm_static,
            self._configs.tts_static,
            self._http,
            self._recorder,
            config=self._configs.repo,
            scope=plugin_id,
            cache=self._cache,
        )

    def preset_choice(self, kind: str) -> AIChoice:
        """This hub's plugin's own choice for ``kind`` (Omnia's default when it has none).

        For a caller that must know what an unpinned call will reach before making it — a
        cache keyed on the model, say. Always Omnia's default on an unscoped hub.
        """
        return self._preset().choice(kind)

    def sound_choice(self) -> AIChoice:
        """What a sound left to this hub's plugin speaks with: its sound (``tts``) choice.

        A choice left on Omnia's default takes Omnia's default voice when that is Auto-detect.
        The voice is Auto-detect (:data:`~omnia.core.intelligence.providers.presets.AUTO_VOICES`,
        each text in the voice ``[tts.auto_voices]`` maps its language to) only while that map
        gives a language a voice: with none, the model's own voice speaks, as the plugin's Model
        section shows it. Omnia's default on an unscoped hub.
        """
        choice = self.preset_choice("tts")
        settings = self._configs.tts_settings
        if (
            not choice.provider
            and not choice.voice
            and settings is not None
            and settings.auto_detect_voice
        ):
            choice = AIChoice(voice=AUTO_VOICES)
        if choice.auto_voice:
            mapping = settings.auto_voices if settings is not None else {}
            if not AutoVoiceMap(mapping).languages():
                return AIChoice(choice.provider, choice.model, choice.mode)
        return choice

    def _request(
        self, kind: str, provider: str, model: str, mode: str = ""
    ) -> AIChoice:
        """What to build for a ``kind`` call: the caller's pin as a pair, else the preset."""
        return self._preset().request(kind, provider, model, mode)

    def _preset(self) -> AIPreset:
        """This hub's plugin's AI preset, read fresh so an edit applies to the next call.

        Nothing for an unscoped hub, or for one over a config that keeps no presets (a snapshot
        hub, a test double): those follow Omnia's default, as every hub did before presets.
        """
        repo = self._configs.repo
        if not self._scope or not hasattr(repo, "ai_preset"):
            return AIPreset()
        return cast("AIPreset", repo.ai_preset(self._scope))

    def llm(
        self,
        *,
        model: str = "",
        image_model: Optional[str] = None,
        provider: str = "",
        mode: str = "",
    ) -> LLMProvider:
        """Build an LLM provider, optionally pinned to a different ``provider``/model.

        With everything empty, returns the plugin's own text choice on a plugin's view
        (:meth:`for_plugin`), else the configured active provider. A smart-notes rule may pin
        its own ``provider`` and model, and a pin wins as a pair — the preset is not consulted.
        The model is fixed at construction (never threaded per call), so the hub builds a
        provider whose config has the model (and ``provider``) overridden — caching by
        ``(provider, model, image_model)`` so repeated rules reuse one instance. ``model``
        overrides the text/chat model; ``image_model`` overrides the image model — they are
        distinct fields on the same provider, so an image rule pins ``image_model`` (a text rule
        pins ``model``) and never clobbers the other.

        Passing ``image_model`` at all — even ``""`` — makes it an image request, answered by
        :meth:`image_llm`: an unpinned one follows the IMAGE choice, never the text one.

        Args:
            provider: Override the active provider name (empty = the configured one).
            model: Override the text model id (empty = the subsection's configured model).
            image_model: Ask for an image provider; its id overrides the image model (empty =
                the image choice's, else the subsection's configured one). ``None``: text.
            mode: Where an endpoint runs a pinned model (``cpu``/``gpu``; "" the server's).
        """
        if image_model is not None:
            return self.image_llm(provider=provider, model=image_model, mode=mode)
        choice = self._request("text", provider, model, mode)
        return self._build_llm(
            choice.provider, choice.model, "", self._mode_of(choice, "text_mode")
        )

    def image_llm(
        self, *, provider: str = "", model: str = "", mode: str = ""
    ) -> LLMProvider:
        """Build the LLM provider an image is generated with.

        ``provider``/``model`` pin it (``model`` is the IMAGE model); unpinned, a plugin's view
        follows that plugin's image choice, and otherwise the configured active provider with
        its configured image model — the text choice is never used for an image.
        """
        choice = self._request("image", provider, model, mode)
        return self._build_llm(
            choice.provider, "", choice.model, self._mode_of(choice, "image_mode")
        )

    def translator(
        self, *, provider: str = "", model: str = "", mode: str = ""
    ) -> TranslationProvider:
        """Build what translates a text (ADR-176), optionally pinned to a ``provider``/model.

        Unpinned, a plugin's view follows that plugin's translation choice, and otherwise
        Omnia's default TEXT provider and model (never the plugin's own text choice); a pin wins
        as a pair. A provider registered as a translation service is built as one; any other is
        a language model's, wrapped in the wording its model expects, and its calls are recorded
        like any text call. Not cached: the language model under it is.

        Args:
            provider: Override the provider name (empty = as above).
            model: Override the model (empty = the provider's configured text model).
            mode: Where an endpoint runs a pinned model (``cpu``/``gpu``; "" the server's).

        Raises:
            ProviderError: If the provider is unknown or its config cannot build it.
        """
        choice = self._request("translate", provider, model, mode)
        if choice.provider in TRANSLATION_REGISTRY:
            return create_translator(choice.to_raw(), self._http)
        llm = self._build_llm(
            choice.provider, choice.model, "", self._mode_of(choice, "text_mode")
        )
        # The id decides how the model is asked, so a choice that names none is resolved.
        runs = choice.model or str(
            self._configs.llm_config(choice.provider).get("model") or ""
        )
        return LanguageModelTranslator(llm, runs)

    def _mode_of(self, choice: AIChoice, card_field: str) -> str:
        """Where an endpoint runs ``choice``'s model, sent as each request's ``X-Omnia-Mode``:
        the choice's mode; else, for the card's own model (no model named), the mode the card
        keeps for it (``card_field``); a model named without a mode leaves it to the server.
        """
        if choice.mode or choice.model:
            return choice.mode
        settings = self._configs.llm_settings
        if settings is None:
            return ""
        name = settings.canonical_provider(choice.provider or settings.provider)
        return str(getattr(settings.subsection(name), card_field, "") or "")

    def _build_llm(
        self, provider: str, model: str, image_model: str, mode: str = ""
    ) -> LLMProvider:
        """The cached LLM provider for exactly this request (no preset is consulted here);
        ``mode`` goes with every request it makes (:meth:`_mode_of`)."""
        # Construction is CHEAP but not always network-free: a gemini_vertex provider resolves a
        # service-account token source, whose first use signs an RS256 JWT and POSTs for an
        # access token. That is exactly why the unpinned path is cached too — see the key below.
        #
        # The UNPINNED call (a rule that pins neither provider nor model — the default for every
        # field) resolves to the active provider, so it keys the same cache entry an
        # explicitly-pinned call to that provider would. Leaving it uncached rebuilt the provider
        # — and with it a token source holding an EMPTY token cache — for every single field of
        # every single note, turning one JWT sign + OAuth round trip per generation into the
        # dominant cost of a batch.
        key = (provider or self._configs.active_llm_name(), model, image_model, mode)

        def build() -> LLMProvider:
            config = self._configs.llm_config(provider)
            config["mode"] = mode
            if model:
                config["model"] = model
            if image_model:
                config["image_model"] = image_model
            built = self._woken(create_llm_provider(config, self._http), config)
            return self._record_llm(
                built, config, self._configs.llm_provider_id(provider)
            )

        return self._cache.get_or_build("llm", self._configs.llm_settings, key, build)

    def tts(
        self, *, provider: str = "", voice: str = "", model: str = "", mode: str = ""
    ) -> TTSProvider:
        """Build a TTS provider, optionally pinned to a different ``provider``.

        Empty ``provider`` builds the configured active provider; a named one builds that
        provider (e.g. a sound field's pinned provider, or an Auto-detect voice's provider).
        Wrapped so each synthesis records usage.

        ``voice`` is the voice the caller will speak with (a sound field's, an Auto-detect
        entry's). Only a deleted 0.5 engine needs it here: a piper voice IS a model in
        omnia-infer (``piper-<voice>``), so the voice decides which model is built (§5.4).

        Cached, under the same lock and for the same measured reason as :meth:`llm`: this is
        called once per audio field of every note, and a google_cloud rebuild mints a fresh
        service-account token source whose empty cache turns one RS256 sign (pure-Python, so it
        holds the GIL and serialises the workers) plus one OAuth round trip into a per-synthesis
        cost. The unpinned call keys the same entry a call naming the active provider would, so
        the default path is cached too — the omission that made the LLM version slow.

        Args:
            provider: Override the active provider name (empty = the configured one).
            voice: The voice the caller will speak with (see above).
            model: The voice model an endpoint of the learner's own speaks with (a sound
                choice's, ADR-034); empty = the one its card names.
            mode: Where that endpoint runs ``model`` (``cpu`` / ``gpu``, ADR-067), sent as
                each request's ``X-Omnia-Mode``; empty = the server's own choice.
        """

        # Keyed on the provider name alone: unlike llm(), a TTS provider carries no per-rule
        # model/voice on the instance (the voice is a per-call argument), so one instance serves
        # every rule that names that provider — except a deleted 0.5 engine, whose voice picks
        # the model it is translated to, and a sound choice that names an endpoint's model.
        name = provider or self._configs.active_tts_name()
        legacy = self._configs.is_legacy_tts(name)

        def build() -> TTSProvider:
            config = self._configs.tts_config(name, voice=voice if legacy else "")
            if model:
                # Another model than the card's: its own mode, never the card's model's.
                config["model"] = model
                config["mode"] = mode
            built = create_tts_provider(config, self._http)
            source = self._configs.sound_source(name, model=model, voice=voice)
            return RecordingTTSProvider(built, self._recorder, source)

        key = f"{name}:{voice}" if legacy else name
        if model:
            # Another model of the same endpoint: an instance of its own.
            key = f"{key}|{model}|{mode}"
        return self._cache.get_or_build("tts", self._configs.tts_settings, key, build)

    def stt(
        self,
        *,
        provider: str = "",
        model: str = "",
        mode: str = "",
        sounds: bool = False,
    ) -> STTProvider:
        """Build a speech-to-text provider, optionally pinned to a ``provider``/``model``.

        Unpinned, a plugin's view follows that plugin's speech-to-text choice and otherwise the
        configured active ``[stt].provider``; a pin wins as a pair. Not cached, unlike
        :meth:`llm`/:meth:`tts`: it is called once per recording rather than once per field of
        a batch, building one is pure construction (no token source to warm), and the local
        engine's server — the expensive part — is reused by the runtime manager anyway. Not
        wrapped for usage recording either: transcription has no row in the Account tab.

        Args:
            provider: Override the active provider name (empty = the configured one).
            model: Override the provider's configured model (empty = its own).
            mode: Where an endpoint runs that model (``cpu``/``gpu``; empty = the server's).
            sounds: The Pronunciation check's Sounds mode asks for a model that hears sounds
                (ADR-101). Anything else never gets one: a stored choice naming a sounds-only
                model is ignored, with a warning, for the configured speech-to-text provider.

        Raises:
            ProviderError: If the provider name is unknown or its config cannot build it.
        """
        config = self._speech_config(provider, model, mode, sounds)
        built = create_stt_provider(config, self._http)
        waker = self._waker(config)
        return built if waker is None else RuntimeWakingSTTProvider(built, waker)

    def streaming_stt(self) -> Optional[StreamingSTTProvider]:
        """The live counterpart of :meth:`stt` (ADR-120): the same choice's model, over
        omnia-infer's ``WebSocket /v1/audio/stream``.

        None for a provider that is no server of the learner's own (a cloud service has no
        live transcription here). Whether the server's model streams at all, and in which
        languages, is the provider's :meth:`~StreamingSTTProvider.languages` to say (blocking:
        a server that is no omnia-infer 1.5 lists no live model). Built per call, like
        :meth:`stt`; the runtime is woken by its first utterance, off the Qt thread.

        Raises:
            ProviderError: As :meth:`stt`: no speech provider or model is chosen.
        """
        from omnia.core.intelligence.providers.infer.streaming import InferStreamingSTT

        config = self._speech_config("", "", "", False)
        if config.get("provider") != "openai_compatible" or not config.get("base_url"):
            return None
        return InferStreamingSTT(config, http=self._http)

    def _speech_config(
        self, provider: str, model: str, mode: str, sounds: bool
    ) -> dict[str, Any]:
        """The flattened config of the speech provider :meth:`stt` builds (and
        :meth:`streaming_stt` streams with).

        Raises:
            ProviderError: No speech provider is chosen, or its endpoint names no model.
        """
        choice = self._translate_legacy_stt(self._request("stt", provider, model, mode))
        config = self._configs.stt_config(choice.provider)
        if not config.get("provider"):
            # A fresh profile has none (ADR-075, D5): say where to choose, not the registry's
            # "unknown provider".
            raise ProviderError(_NO_SPEECH_PROVIDER)
        unset = config.pop("endpoint_without_model", False)
        if choice.model:
            # A model of the choice's own: its mode, never the card's model's.
            config["model"] = choice.model
            config["mode"] = choice.mode
        elif unset:
            preset = self.preset_choice("stt")
            if not (preset.provider == choice.provider and preset.model):
                # The protocol's own default (``whisper-1``) is not a model a server of the
                # learner's own serves: say where to choose one instead of sending it.
                raise ProviderError(_NO_ENDPOINT_SPEECH_MODEL)
            # The endpoint named alone is the plugin's own choice: its model goes with it.
            config["model"] = preset.model
            config["mode"] = preset.mode
        if not sounds:
            config = self._words_only(config)
        return config

    def _words_only(self, config: dict[str, Any]) -> dict[str, Any]:
        """``config``, or the configured ``[stt]`` provider's when it names a model that hears
        sounds only (``PhonemeModels``): such a model cannot write the words grading reads.

        Raises:
            ProviderError: When the configured provider has no words model either.
        """
        from omnia.core.intelligence.providers.stt.phonemes import PhonemeModels

        model = str(config.get("model") or "")
        if not PhonemeModels.hears_sounds_only(model):
            return config
        _logger.warning(
            "providers: %r hears sounds, not words: using the configured speech model",
            model,
        )
        fallback = self._configs.stt_config()
        if (
            not fallback.get("provider")
            or fallback.pop("endpoint_without_model", False)
            or PhonemeModels.hears_sounds_only(str(fallback.get("model") or ""))
        ):
            raise ProviderError(_NO_ENDPOINT_SPEECH_MODEL)
        return fallback

    def _translate_legacy_stt(self, choice: AIChoice) -> AIChoice:
        """``faster_whisper`` (deleted, §5.1) → the local endpoint's ``whisper-<size>`` (§5.4).

        The RESOLVED name is translated: an unpinned call (no pin, no preset) falls back to
        ``[stt].provider``, which may itself be the deleted engine. Any other choice is returned
        unchanged. A snapshot hub (no ``config`` repo injected) cannot resolve the local
        endpoint, so it leaves the choice for the registry to report as an unknown provider.

        ``choice.model`` only, never ``settings.endpoint_model``: that field belongs to a
        custom endpoint, not to this deleted engine, and may still hold a stale full model id
        from before the learner switched back to it (§5.4). The translator reads the size from
        ``[stt.faster_whisper].model`` instead.
        """
        repo = self._configs.repo
        settings = self._configs.stt_settings()
        name = choice.provider or (settings.provider if settings is not None else "")
        if repo is None or name != "faster_whisper":
            return choice
        from omnia.core.intelligence.providers.infer.legacy_choices import (
            LegacyChoiceTranslator,
        )

        return LegacyChoiceTranslator(repo).stt(AIChoice(name, choice.model))

    def embedder(self) -> Embedder:
        """Sentence embeddings over an endpoint's ``/v1/embeddings`` (ADR-071).

        A plugin's view follows that plugin's own sentence-embedding choice (ADR-034): its
        endpoint, model and mode, the mode sent as each request's ``X-Omnia-Mode``. Otherwise
        Omnia's default: ``[embeddings]`` names the endpoint and model; with none chosen, THIS
        computer's own omnia-infer endpoint and the model picked on its card's Sentence
        embedding row (:meth:`ProviderConfigs.embeddings_config`). Built per call, so a changed
        choice applies to the next one. Raises nothing here: an endpoint with no model picked,
        or one that cannot answer, is reported by the first ``embed``.
        """
        from omnia.core.intelligence.providers.infer.embedder import InferEmbedder

        config = self._configs.embeddings_config(self.preset_choice("embeddings"))
        return InferEmbedder(config, http=self._http)

    def embedding_model(self) -> str:
        """The id of the sentence-embedding model :meth:`embedder` reaches now (``""``: none).

        For a feature whose check depends on the model (one that reads English only, or many
        languages) and must know before it asks: the same choice :meth:`embedder` resolves.
        """
        config = self._configs.embeddings_config(self.preset_choice("embeddings"))
        return str(config.get("model", "") or "")

    def page_reader(self) -> InferPageReader:
        """The text on a picture or a PDF page, read over an endpoint's ``/v1/ocr`` (ADR-148):
        the model picked on its card's Text-in-pictures row, this computer's omnia-infer first
        (:meth:`ProviderConfigs.ocr_config`). Built per call; raises nothing here: with no
        model picked, the first ``read`` says so."""
        from omnia.core.intelligence.providers.infer.ocr import InferPageReader

        return InferPageReader(self._configs.ocr_config(), http=self._http)

    def speech_detector(
        self, provider: str = "", model: str = "", mode: str = ""
    ) -> InferSpeechDetector:
        """Whether a live recording is speech, by a voice-activity ``model`` of endpoint
        ``provider`` over its ``WebSocket /v1/audio/activity`` (omnia-infer 1.7, ADR-149);
        blank: the card's own, this computer's omnia-infer first
        (:meth:`ProviderConfigs.vad_default`). Built per listen; raises nothing here: what
        cannot be reached is the track's ``failure``."""
        from omnia.core.intelligence.providers.infer.voice_activity import (
            InferSpeechDetector,
        )

        config = self._configs.vad_config(AIChoice(provider, model, mode))
        return InferSpeechDetector(config, http=self._http)

    def transcript_scorer(
        self, provider: str, model: str, mode: str = ""
    ) -> InferScorer:
        """Candidate transcripts scored against a clip by ``model`` on endpoint ``provider``
        (omnia-infer 1.3's ``POST /v1/audio/score``; a model of kind ``score``), run in
        ``mode`` when it names one. Built per call; raises nothing here: a choice that names
        no model, or an endpoint that cannot score, is reported by the first ``score``.
        """
        from omnia.core.intelligence.providers.infer.hearing import InferScorer

        config = self._configs.endpoint_stt_config(provider) if provider else {}
        config.update(model=model, mode=mode)
        return InferScorer(config, http=self._http)

    def can_score(self, provider: str, model: str) -> bool:
        """Whether ``model`` on endpoint ``provider`` scores transcripts, as known without
        asking it: the endpoint's omnia-infer catalog, as a model picker last read it, lists
        it among the Scoring models (the Scoring model picker's own test), and it has not
        refused to score since (:class:`~..infer.hearing.ScoreSupport`).

        Never a request (the reviewer asks it on the Qt thread): False when that catalog was
        not read this session, and for any server that is no omnia-infer.
        """
        from omnia.core.components.config.models import custom_provider_label
        from omnia.core.intelligence.providers.endpoints import EndpointModelLister
        from omnia.core.intelligence.providers.infer.hearing import ScoreSupport

        if not custom_provider_label(provider) or not model:
            return False  # only an endpoint of the learner's own has a catalog
        config = self._configs.endpoint_stt_config(provider)
        if ScoreSupport.refused(str(config.get("base_url", "") or ""), model):
            return False
        return EndpointModelLister(self._configs.llm_settings).catalog_scores(
            provider, model
        )

    def read_catalog(self, provider: str) -> None:
        """Read endpoint ``provider``'s omnia-infer catalog now, so :meth:`can_score` knows its
        Scoring models without a model picker drawn this session (TODO 71).

        Blocking: call it off the Qt thread. Only an endpoint of the learner's own has one;
        reading it never starts a runtime, and one that cannot be read is logged by the lister
        and stays unknown (no Scoring model by default, as before).
        """
        from omnia.core.components.config.models import custom_provider_label
        from omnia.core.intelligence.providers.endpoints import EndpointModelLister

        if custom_provider_label(provider):
            EndpointModelLister(self._configs.llm_settings).fetch(provider, "score")

    def sound_alikes(self) -> InferSoundAlikes:
        """The words that sound like a word, asked of the learner's endpoints (omnia-infer
        1.3's ``GET /v1/audio/neighbours``, no model): this hub's speech endpoint first when it
        is one of them, then every endpoint run by a local runtime, then the rest."""
        from omnia.core.intelligence.providers.infer.hearing import InferSoundAlikes

        endpoints = self.endpoints()
        default = self._configs.stt_settings()
        speech = self._request("stt", "", "").provider or str(
            getattr(default, "provider", "") or ""
        )
        configs = [self._configs.endpoint_stt_config(name) for name in endpoints]
        order = sorted(
            range(len(endpoints)),
            key=lambda i: (endpoints[i] != speech, not configs[i].get("runtime")),
        )
        return InferSoundAlikes([configs[i] for i in order], http=self._http)

    def endpoints(self) -> list[str]:
        """The provider ids of the user's own endpoints (``custom:<label>``), in their order.

        What a two-source model picker offers as Remote beside a kind's cloud providers: an
        endpoint speaks the OpenAI protocol for every kind it serves.
        """
        settings = self._configs.llm_settings
        return list(settings.custom_providers()) if settings is not None else []

    def llm_settings(self) -> Optional[LLMSettings]:
        """The current LLM settings (where the endpoints live), or None for a bare hub."""
        return self._configs.llm_settings

    def offered(self, kind: str, registry: Mapping[str, Any]) -> dict[str, Any]:
        """``registry`` with only the providers a ``kind`` picker offers here (``ProviderOffer``).

        A bare hub, with no settings to read, offers the whole registry.
        """
        settings = self._configs.llm_settings
        if settings is None:
            return dict(registry)
        from omnia.core.intelligence.providers.hub.views.provider_offer import (
            ProviderOffer,
        )

        offer = ProviderOffer(
            settings, self._configs.tts_settings, self._configs.stt_settings()
        )
        return offer.registry(kind, registry)

    def endpoint_models(self, provider: str, kind: str) -> list[str]:
        """The models endpoint ``provider`` serves for ``kind`` (its card's), for a picker.

        For ``stt``, a card that names none, on the endpoint that is Omnia's default speech
        provider, offers Omnia's default speech model: what a call naming that endpoint alone
        reads (:meth:`ProviderConfigs.stt_config`), so the picker is never blank beside it.
        """
        settings = self._configs.llm_settings
        models = (
            settings.endpoint_models(provider, kind) if settings is not None else []
        )
        if models or kind != "stt":
            return models
        stt = self._configs.stt_settings()
        if stt is not None and stt.endpoint_model and stt.provider == provider:
            return [stt.endpoint_model]
        return models

    def tts_speed(self) -> float:
        """The configured pace for every generated voice, ``1.0`` being the voice's own.

        The central default a Smart Notes field falls back to when it pins no rate of its own.
        Read through the hub rather than from the settings directly so a live config change is
        picked up the same way a provider change is — the caller holds a hub, not a snapshot.
        """
        settings = self._configs.tts_settings
        if settings is None:
            return TTS_NORMAL_SPEED
        return tts_speed_module.clamp(getattr(settings, "speed", TTS_NORMAL_SPEED))

    def resolve_auto_voice(self, lang: str, *, reason: object = "") -> tuple[str, str]:
        """Resolve the global Auto-detect ``(provider, voice)`` for a language code.

        ``[tts.auto_voices]`` is the SOLE source of truth for an Auto-detect field's voice (see
        :meth:`~.auto_voice.AutoVoiceMap.resolve`, which also says what happens when detection
        produced no code).

        Raises:
            ProviderError: When ``lang`` has no Auto-detect voice configured.
        """
        settings = self._configs.tts_settings
        mapping = settings.auto_voices if settings else {}
        return AutoVoiceMap(mapping).resolve(lang, reason=reason)

    @staticmethod
    def _woken(provider: LLMProvider, config: dict[str, Any]) -> LLMProvider:
        """``provider``, woken before each call when its endpoint is served by a local runtime.

        An endpoint is a runtime's when it points at the address the runtime serves on (the
        learner added it from the runtime's row, ADR-068) or names it in ``runtime`` (an endpoint
        an older build registered, ADR-049). The runtime's registered waker then decides, per
        call, whether the server may be started — the hub only asks. With no waker for it, the
        endpoint is used as it is.
        """
        waker = ProviderHub._waker(config)
        if waker is None:
            return provider
        return RuntimeWakingLLMProvider(provider, waker)

    @staticmethod
    def _waker(config: dict[str, Any]) -> Optional[RuntimeWaker]:
        """The waker of the runtime serving a flattened endpoint config, or None."""
        return endpoint_waker(
            str(config.get("runtime", "") or ""), str(config.get("base_url", "") or "")
        )

    def _record_llm(
        self, provider: LLMProvider, config: dict[str, Any], provider_id: str
    ) -> LLMProvider:
        """Wrap ``provider`` so each generation records usage under its configured
        ``provider_id`` and the right model.

        Text records under ``config['model']`` (the resolved text model) and image under
        ``config['image_model']`` — the two are distinct on the same provider, so the recorder
        must not log an image call under the text model.
        """
        return RecordingLLMProvider(
            provider,
            self._recorder,
            model=str(config.get("model", "")) or "(default)",
            image_model=str(config.get("image_model", "")),
            provider=provider_id,
        )
