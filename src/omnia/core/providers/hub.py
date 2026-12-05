"""The provider hub: builds the configured LLM/TTS/STT providers from config, and caches them.

:class:`ProviderHub` is handed to plugins via the ``PluginContext`` (each plugin gets a view of
the one hub, :meth:`ProviderHub.for_plugin`); :class:`ProviderCache` holds what the hub and every
view of it have built; :func:`split_provider_voice` reads an Auto-detect ``"provider:voice"``
mapping. Re-exported by :mod:`omnia.core.providers`, which is where callers import them from.
"""

from __future__ import annotations

import threading
from collections.abc import Callable, Hashable
from typing import TYPE_CHECKING, Any, Optional, TypeVar, cast

from pydantic import BaseModel

from omnia.core.i18n import Text
from omnia.core.providers.endpoints.waking import RuntimeWakingLLMProvider
from omnia.core.providers.endpoints.waking_stt import RuntimeWakingSTTProvider
from omnia.core.providers.errors import ProviderError
from omnia.core.providers.llm import LLMProvider, create_llm_provider
from omnia.core.providers.presets import AIChoice, AIPreset
from omnia.core.providers.stt import STTProvider, create_stt_provider
from omnia.core.providers.tts import TTSProvider, create_tts_provider
from omnia.core.providers.tts import speed as tts_speed_module
from omnia.core.providers.tts.speed import NORMAL as TTS_NORMAL_SPEED
from omnia.core.providers.usage import (
    RecordingLLMProvider,
    RecordingTTSProvider,
    UsageRecorder,
    default_recorder,
)
from omnia.core.runtime.wakers import runtime_waker

if TYPE_CHECKING:
    from omnia.core.config.models import LLMSettings, STTSettings, TTSSettings
    from omnia.core.network.http import HttpClient
    from omnia.core.providers.embedding import Embedder

#: What a use of the retired ``openai_compatible`` slot is told when the slot had no address,
#: so there was nothing to move into a named endpoint (ADR-022).
#: What a transcription through one of the user's endpoints is told when neither the endpoint
#: nor the choice names a speech model (omnia-infer installs with none).
_NO_ENDPOINT_SPEECH_MODEL = Text(
    "This endpoint has no speech model chosen: pick one in AI settings → 🔑 Keys → its card → "
    "Models & mode (or choose its model where this feature's model is chosen).",
    "Endpoint này chưa chọn model giọng nói: hãy chọn trong Cài đặt AI → 🔑 Key → thẻ của nó → "
    "Model & chế độ (hoặc chọn model của nó ở chỗ chọn model của tính năng này).",
)
_NO_AUTO_VOICE = Text(
    "No Auto-detect voice set for language {lang} — configure it in "
    "Sound → Auto-detect voices.",
    "Chưa đặt giọng tự nhận diện cho ngôn ngữ {lang} — hãy thiết lập trong "
    "Âm thanh → Giọng tự nhận diện.",
)
_RETIRED_SLOT = Text(
    "“Self-hosted / OpenAI-compatible” is now a named endpoint. Add your server under "
    "Tools → Omnia → AI → Settings → 🔑 Keys → Add endpoint, then choose it for "
    "this field or as the Default model.",
    "“Self-hosted / OpenAI-compatible” giờ là một endpoint có tên. Hãy thêm server của bạn "
    "trong Tools → Omnia → AI → Cài đặt → 🔑 Key → Thêm endpoint, rồi chọn nó cho "
    "field này hoặc làm model mặc định.",
)


#: What :meth:`ProviderCache.get_or_build` returns: whatever its ``build`` makes.
_Built = TypeVar("_Built")


class ProviderCache:
    """The providers a hub has built, shared by the hub and every per-plugin view of it.

    Building a provider is not always free (a gemini_vertex or google_cloud rebuild mints a
    token source with an EMPTY cache: an RS256 sign plus an OAuth round trip), which is why the
    hub caches what it builds. A view scoped to one plugin (:meth:`ProviderHub.for_plugin`)
    resolves which provider and model to ask for differently, but the instance it ends up with
    is the same one any other view would build for that request — so all of them share this
    one cache instead of each warming its own.

    Per kind (``"llm"``, ``"tts"``), the entries remember the settings object they were built
    against: a config reload yields a NEW settings object, so a mismatch means every entry of
    that kind is stale and is dropped. The two kinds reload independently, so a voice edit does
    not throw away LLM providers whose token sources are still warm, and vice versa.
    """

    def __init__(self) -> None:
        # ``llm()``/``tts()`` run on background generation threads (QueryOp), so every read and
        # write of the entries and their refs holds this. ONE lock for both kinds: construction
        # is short, the two are never held nested, and two locks would be two things to reason
        # about for no measurable gain.
        self._lock = threading.Lock()
        self._entries: dict[str, dict[Hashable, Any]] = {}
        self._refs: dict[str, object] = {}

    def get_or_build(
        self,
        kind: str,
        settings_ref: object,
        key: Hashable,
        build: Callable[[], _Built],
    ) -> _Built:
        """The provider cached under ``(kind, key)``, built and kept on first use.

        The lock is held across invalidate + get + build + set, so two workers asking for the
        same provider at once build it once.

        Args:
            kind: Which family of entries (``"llm"`` / ``"tts"``).
            settings_ref: The settings object the caller resolved ``key`` against. When it is
                not the one this kind's entries were built against, they are all dropped first.
            key: What identifies one built provider within the kind.
            build: Makes the provider when there is no entry yet. Must be pure construction
                (ADR-014): it runs under the lock.
        """
        with self._lock:
            entries = self._entries.setdefault(kind, {})
            if kind not in self._refs or self._refs[kind] is not settings_ref:
                entries.clear()
                self._refs[kind] = settings_ref
            cached = entries.get(key)
            if cached is None:
                cached = build()
                entries[key] = cached
            return cast("_Built", cached)


def split_provider_voice(value: str) -> tuple[str, str]:
    """Split a ``"provider:voice"`` Auto-detect mapping into its parts.

    Splits on the FIRST ``":"`` so a voice id that itself contains a colon stays intact.

    Args:
        value: A ``"<provider>:<voice>"`` string from ``[tts.auto_voices]``.

    Returns:
        ``(provider, voice)``; both empty for a blank value, ``voice`` empty when no colon.
    """
    provider, sep, voice = value.partition(":")
    if not sep:
        return value, ""
    return provider, voice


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
        # cycle with omnia.core.config.
        self._config = config
        self._llm_settings_static = llm_settings
        self._tts_settings_static = tts_settings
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
            self._llm_settings_static,
            self._tts_settings_static,
            self._http,
            self._recorder,
            config=self._config,
            scope=plugin_id,
            cache=self._cache,
        )

    def preset_choice(self, kind: str) -> AIChoice:
        """This hub's plugin's own choice for ``kind`` (Omnia's default when it has none).

        For a caller that must know what an unpinned call will reach before making it — a
        cache keyed on the model, say. Always Omnia's default on an unscoped hub.
        """
        return self._preset().choice(kind)

    def _request(self, kind: str, provider: str, model: str) -> AIChoice:
        """What to build for a ``kind`` call: the caller's pin as a pair, else the preset."""
        return self._preset().request(kind, provider, model)

    def _preset(self) -> AIPreset:
        """This hub's plugin's AI preset, read fresh so an edit applies to the next call.

        Nothing for an unscoped hub, or for one over a config that keeps no presets (a snapshot
        hub, a test double): those follow Omnia's default, as every hub did before presets.
        """
        if not self._scope or not hasattr(self._config, "ai_preset"):
            return AIPreset()
        return cast("AIPreset", self._config.ai_preset(self._scope))

    @property
    def _llm_settings(self) -> Optional[LLMSettings]:
        """The current LLM settings — read FRESH from the repo when one was injected.

        With a ``config`` repo, returns its latest ``llm_settings()`` (a new object after each
        reload) so a live edit is seen without a restart; otherwise the constructor snapshot. All
        internal reads go through this property, so they transparently pick up the fresh object.
        """
        if self._config is not None:
            # ``_config`` is Any (loosely typed to avoid an import cycle); the repo contract is
            # that ``llm_settings()`` returns LLMSettings.
            return cast("LLMSettings", self._config.llm_settings())
        return self._llm_settings_static

    @property
    def _tts_settings(self) -> Optional[TTSSettings]:
        """The current TTS settings — read FRESH from the repo when one was injected.

        See :attr:`_llm_settings`; same fresh-vs-snapshot rule for the TTS side.
        """
        if self._config is not None:
            # See :attr:`_llm_settings`: ``_config`` is Any; the repo returns TTSSettings here.
            return cast("TTSSettings", self._config.tts_settings())
        return self._tts_settings_static

    def _llm_config(self, provider: str = "") -> dict[str, Any]:
        """Flatten the active (or named ``provider``) ``[llm.<provider>]`` subsection.

        Maps ``text_model`` → ``model`` for the registry; ``image_model`` passes through.
        ``provider`` selects a non-active subsection (a per-rule override); empty = the
        configured active provider.
        """
        settings = self._llm_settings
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

    def _vertex_auth(self) -> dict[str, Any]:
        """The Google service-account auth from ``[llm.gemini_vertex]`` (for google_cloud TTS)."""
        if self._llm_settings is None:
            return {}
        return self._llm_settings.gemini_vertex.google_auth()

    def _tts_config(self, provider: str = "") -> dict[str, Any]:
        """Flatten the active (or named ``provider``) ``[tts.<provider>]`` subsection.

        ``provider`` selects a non-active subsection (e.g. an Auto-detect voice's provider, or a
        per-field override); empty = the configured active provider. Keeps the google_cloud
        vertex-auth bridge for whichever provider is google_cloud.
        """
        settings = self._tts_settings
        if settings is None:
            return {"provider": provider} if provider else {}
        name = provider or settings.provider
        config: dict[str, Any] = {"provider": name}
        sub = getattr(settings, name, None)
        if isinstance(sub, BaseModel):
            config.update(sub.dict())
        # google_cloud authenticates with the same Google service account as gemini_vertex.
        if name == "google_cloud":
            config = {**self._vertex_auth(), **config}
        return config

    def llm(
        self,
        *,
        model: str = "",
        image_model: Optional[str] = None,
        provider: str = "",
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
        """
        if image_model is not None:
            return self.image_llm(provider=provider, model=image_model)
        choice = self._request("text", provider, model)
        return self._build_llm(choice.provider, choice.model, "")

    def image_llm(self, *, provider: str = "", model: str = "") -> LLMProvider:
        """Build the LLM provider an image is generated with.

        ``provider``/``model`` pin it (``model`` is the IMAGE model); unpinned, a plugin's view
        follows that plugin's image choice, and otherwise the configured active provider with
        its configured image model — the text choice is never used for an image.
        """
        choice = self._request("image", provider, model)
        return self._build_llm(choice.provider, "", choice.model)

    def _build_llm(self, provider: str, model: str, image_model: str) -> LLMProvider:
        """The cached LLM provider for exactly this request (no preset is consulted here)."""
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
        key = (provider or self._active_llm_name(), model, image_model)

        def build() -> LLMProvider:
            config = self._llm_config(provider)
            if model:
                config["model"] = model
            if image_model:
                config["image_model"] = image_model
            built = self._woken(create_llm_provider(config, self._http), config)
            return self._record_llm(built, config)

        return self._cache.get_or_build("llm", self._llm_settings, key, build)

    def _active_llm_name(self) -> str:
        """The configured active LLM provider name (empty when there are no settings)."""
        settings = self._llm_settings
        return str(settings.provider) if settings is not None else ""

    def tts(self, *, provider: str = "") -> TTSProvider:
        """Build a TTS provider, optionally pinned to a different ``provider``.

        Empty ``provider`` builds the configured active provider; a named one builds that
        provider (e.g. a sound field's pinned provider, or an Auto-detect voice's provider).
        Wrapped so each synthesis records usage.

        Cached, under the same lock and for the same measured reason as :meth:`llm`: this is
        called once per audio field of every note, and a google_cloud rebuild mints a fresh
        service-account token source whose empty cache turns one RS256 sign (pure-Python, so it
        holds the GIL and serialises the workers) plus one OAuth round trip into a per-synthesis
        cost. The unpinned call keys the same entry a call naming the active provider would, so
        the default path is cached too — the omission that made the LLM version slow.

        Args:
            provider: Override the active provider name (empty = the configured one).
        """

        # Keyed on the provider name alone: unlike llm(), a TTS provider carries no per-rule
        # model/voice on the instance (the voice is a per-call argument), so one instance serves
        # every rule that names that provider.
        def build() -> TTSProvider:
            built = create_tts_provider(self._tts_config(provider), self._http)
            return RecordingTTSProvider(built, self._recorder)

        key = provider or self._active_tts_name()
        return self._cache.get_or_build("tts", self._tts_settings, key, build)

    def _active_tts_name(self) -> str:
        """The configured active TTS provider name (empty when there are no settings)."""
        settings = self._tts_settings
        return str(settings.provider) if settings is not None else ""

    def stt(self, *, provider: str = "", model: str = "") -> STTProvider:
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

        Raises:
            ProviderError: If the provider name is unknown or its config cannot build it.
        """
        choice = self._request("stt", provider, model)
        config = self._stt_config(choice.provider)
        unset = config.pop("endpoint_without_model", False)
        if choice.model:
            config["model"] = choice.model
        elif unset:
            # The protocol's own default (``whisper-1``) is not a model a server of the
            # learner's own serves: say where to choose one instead of sending it.
            raise ProviderError(_NO_ENDPOINT_SPEECH_MODEL)
        built = create_stt_provider(config, self._http)
        waker = runtime_waker(str(config.get("runtime", "") or ""))
        return built if waker is None else RuntimeWakingSTTProvider(built, waker)

    def embedder(self) -> Embedder:
        """Sentence vectors from the local ``speech`` runtime (built per call; it is cheap).

        Raises nothing here: an uninstalled runtime is reported by the first ``embed``.
        """
        from omnia.core.runtime.speech.sidecar import LocalEmbedder

        return LocalEmbedder()

    def endpoints(self) -> list[str]:
        """The provider ids of the user's own endpoints (``custom:<label>``), in their order.

        What a two-source model picker offers as Remote beside a kind's cloud providers: an
        endpoint speaks the OpenAI protocol for every kind it serves.
        """
        settings = self._llm_settings
        return list(settings.custom_providers()) if settings is not None else []

    def llm_settings(self) -> Optional[LLMSettings]:
        """The current LLM settings (where the endpoints live), or None for a bare hub."""
        return self._llm_settings

    def endpoint_models(self, provider: str, kind: str) -> list[str]:
        """The models endpoint ``provider`` serves for ``kind`` (its card's), for a picker."""
        settings = self._llm_settings
        return settings.endpoint_models(provider, kind) if settings is not None else []

    def _stt_config(self, provider: str = "") -> dict[str, Any]:
        """Flatten the active (or named ``provider``) ``[stt.<provider>]`` subsection.

        One of the user's own endpoints (``custom:<label>``) is asked with its address and key
        from ``[llm.custom.<label>]``: an OpenAI-compatible server may serve
        ``/audio/transcriptions`` beside its chat models (omnia-infer does), so it needs no
        speech section of its own.
        """
        from omnia.core.config.models import custom_provider_label

        if custom_provider_label(provider):
            return self._endpoint_stt_config(provider)
        settings = self._stt_settings()
        if settings is None:
            return {"provider": provider} if provider else {}
        name = provider or settings.provider
        if custom_provider_label(name):
            # Omnia's default is an endpoint: its model is kept beside the choice.
            endpoint = self._endpoint_stt_config(name)
            if settings.endpoint_model:
                endpoint["model"] = settings.endpoint_model
                endpoint.pop("endpoint_without_model", None)
            return endpoint
        config: dict[str, Any] = {"provider": name}
        sub = getattr(settings, name, None)
        if isinstance(sub, BaseModel):
            config.update(sub.dict())
        return config

    def _endpoint_stt_config(self, provider: str) -> dict[str, Any]:
        """An endpoint of the user's own as an OpenAI-compatible speech-to-text config.

        Its model is the endpoint's ``stt_model`` (a pin's model wins, in :meth:`stt`); its
        ``runtime`` makes :meth:`stt` wake the local server first. An endpoint that no longer
        exists is left as its own name, which the registry reports as unknown (the same rule
        :meth:`_llm_config` keeps for a removed endpoint).
        """
        settings = self._llm_settings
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

    def _stt_settings(self) -> Optional[STTSettings]:
        """The STT settings, read fresh from the repo (None for a snapshot hub without them).

        A snapshot hub predates the STT kind and is only built by Smart Notes dialogs, which
        never transcribe; it therefore has no STT snapshot and builds from defaults.
        """
        if self._config is None or not hasattr(self._config, "stt_settings"):
            return None
        return cast("STTSettings", self._config.stt_settings())

    def tts_speed(self) -> float:
        """The configured pace for every generated voice, ``1.0`` being the voice's own.

        The central default a Smart Notes field falls back to when it pins no rate of its own.
        Read through the hub rather than from the settings directly so a live config change is
        picked up the same way a provider change is — the caller holds a hub, not a snapshot.
        """
        settings = self._tts_settings
        if settings is None:
            return TTS_NORMAL_SPEED
        return tts_speed_module.clamp(getattr(settings, "speed", TTS_NORMAL_SPEED))

    def resolve_auto_voice(self, lang: str, *, reason: object = "") -> tuple[str, str]:
        """Resolve the global Auto-detect ``(provider, voice)`` for a language code.

        Looks ``lang`` up in ``[tts.auto_voices]`` and splits the stored ``"provider:voice"``
        string. This is the SOLE source of truth for an Auto-detect field's voice — it never
        consults the catalog or any fetched/cached voice list, so a saved mapping works even on
        a machine that never refreshed voices.

        Args:
            lang: The detected ISO 639-1 language code.
            reason: Why detection produced no code, when that is what happened. Quoted verbatim
                in the error — a caller that swallowed the provider's own message is the only
                thing that knows it, and without it the user is told to configure something
                they already configured.

        Returns:
            ``(provider, voice)`` for ``lang``.

        Raises:
            ProviderError: When ``lang`` has no Auto-detect voice configured.
        """
        mapping = self._tts_settings.auto_voices if self._tts_settings else {}
        lang = (lang or "").strip()
        if not lang:
            # The language could not be detected at all — no LLM configured, a provider error,
            # or nothing to detect from. Blaming the Auto-detect map for language '' (which is
            # what this used to do) points the user at the wrong setting entirely.
            if len(mapping) == 1:
                # Exactly one Auto-detect voice is configured, so there is nothing to choose
                # between: use it rather than fail over a detection that was only advisory.
                value = next(iter(mapping.values()))
            else:
                detail = (
                    Text(
                        " Detection failed with: {reason}.",
                        " Lỗi khi nhận diện: {reason}.",
                    ).format(reason=reason)
                    if reason
                    else ""
                )
                raise ProviderError(
                    Text(
                        "Could not detect the language of the text, so no Auto-detect voice "
                        "could be chosen.{detail} Pin a voice on the field, set the field's "
                        "Language, or make sure a text provider is configured for language "
                        "detection.",
                        "Không nhận diện được ngôn ngữ của văn bản nên không chọn được giọng "
                        "tự nhận diện.{detail} Hãy ghim một giọng cho field, đặt Ngôn ngữ cho "
                        "field, hoặc bảo đảm đã cấu hình một nhà cung cấp văn bản để nhận diện "
                        "ngôn ngữ.",
                    ).format(detail=detail)
                )
        else:
            value = mapping.get(lang, "")
        # A present mapping resolves; the voice MAY be empty for a language-only provider (e.g.
        # "google_translate:"), which synthesizes from the language directly.
        if not value or not split_provider_voice(value)[0]:
            raise ProviderError(_NO_AUTO_VOICE.format(lang=repr(lang)))
        provider, voice = split_provider_voice(value)
        return provider, voice

    @staticmethod
    def _woken(provider: LLMProvider, config: dict[str, Any]) -> LLMProvider:
        """``provider``, woken before each call when its endpoint is served by a local runtime.

        An endpoint names its runtime in ``runtime`` (omnia-infer writes ``"omnia_infer"`` on the
        endpoint it registers, ADR-049; one omnia-llm 0.3 registered says ``"omnia_llm"``, whose
        waker is the same). The runtime's registered waker then decides, per call,
        whether the server may be started — the hub only asks. With no waker registered for
        that name, the endpoint is used as it is.
        """
        waker = runtime_waker(str(config.get("runtime", "") or ""))
        if waker is None:
            return provider
        return RuntimeWakingLLMProvider(provider, waker)

    def _record_llm(self, provider: LLMProvider, config: dict[str, Any]) -> LLMProvider:
        """Wrap ``provider`` so each generation records usage under the right model.

        Text records under ``config['model']`` (the resolved text model) and image under
        ``config['image_model']`` — the two are distinct on the same provider, so the recorder
        must not log an image call under the text model.
        """
        return RecordingLLMProvider(
            provider,
            self._recorder,
            model=str(config.get("model", "")) or "(default)",
            image_model=str(config.get("image_model", "")),
        )
