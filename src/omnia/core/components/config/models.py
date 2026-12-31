"""Pydantic v1 models for Omnia's CORE configuration (non-plugin).

Holds only the cross-cutting config: the log level, the plugin enable-map, and the LLM/TTS
provider settings — these are core seams, not features. Each FEATURE owns its own settings
model in ``plugins/<plugin>/config.py`` (resolved via the registry by
:meth:`~omnia.core.components.config.repository.ConfigRepository.feature_settings`), so this module never
imports ``omnia.plugins`` and the coupling rule (``core/* never imports plugins/*``) holds.
:class:`OmniaConfig` validates only the core sections and tolerates the per-plugin sections
(it is a :class:`~omnia.core.components.config.base.PersistedModel`, so unknown keys ride along instead
of raising); the repository keeps the raw merged dict for plugin sections.

Every model here is persisted — ``[plugins]`` into the synced collection config, ``[llm]``/
``[tts]`` into ``providers.toml`` — and is therefore read by whatever Omnia version the user
runs on each device, so they all extend
:class:`~omnia.core.components.config.base.PersistedModel` (see that module for why unknown keys must
survive rather than raise or be dropped).

Pydantic v1 is used because v2 depends on the compiled (Rust) ``pydantic_core`` wheel, which
is not pure-Python and would break the single cross-platform ``.ankiaddon``. v1 has a
pure-Python core, so it vendors cleanly for both macOS and Windows.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any, ClassVar, Optional

from pydantic import BaseModel, Field, root_validator

from omnia.core.components.config.base import PersistedModel
from omnia.core.intelligence.providers.tts.speed import NORMAL as TTS_NORMAL_SPEED


# --- LLM provider settings ------------------------------------------------------------
# One subsection per provider: the top-level ``provider`` selects which subsection is
# active, so only the active provider's credentials need filling in. The model ids
# (text/image/embedding) are common to every provider, so they live on a shared base; each
# provider subclass adds only its own API auth and tweaks model defaults.
class LLMModelSettings(PersistedModel):
    """Model ids + sampling shared by every LLM provider subsection.

    ``embedding_model`` is an endpoint's sentence-vectors model, picked on its card in 🔑 Keys
    and read by :meth:`~omnia.core.intelligence.providers.hub.ProviderHub.embedder` (ADR-071).
    ``temperature`` is the per-provider default sampling temperature used for text generation
    (overridable per process via ``OMNIA_LLM_TEMPERATURE``; see :mod:`omnia.envs`).
    """

    text_model: str = ""
    image_model: str = ""
    embedding_model: str = ""
    temperature: float = 0.7

    def is_set_up(self) -> bool:
        """Whether the credentials a call needs are filled in (each provider says which).

        What lets a fresh profile open its AI settings without an error: a provider nobody has
        set up yet is shown as "not set up", never asked for its balance or marked in use.
        """
        return True


class GeminiVertexLLMSettings(LLMModelSettings):
    """``gemini_vertex``: Google Cloud auth (project + one credential strategy) + model ids.

    Auth — set exactly one strategy: ``credentials_path`` (a service-account JSON key) or a
    pasted short-lived ``access_token``. The add-on never shells out to the ``gcloud`` CLI.
    This is also the Google auth reused by the ``google_cloud`` TTS provider.
    """

    # --- Google auth (also reused by the google_cloud TTS provider) ---
    project: str = ""
    location: str = "global"
    credentials_path: str = ""
    access_token: str = ""
    text_model: str = "gemini-2.5-flash"

    # The auth field names live here, next to the fields, so the google_cloud TTS bridge
    # can derive them instead of duplicating the list elsewhere (avoids drift).
    _AUTH_FIELDS: ClassVar[tuple[str, ...]] = (
        "project",
        "location",
        "credentials_path",
        "access_token",
    )

    def google_auth(self) -> dict[str, Any]:
        """Return just the Google service-account auth fields (for the google_cloud TTS bridge)."""
        return self.dict(include=set(self._AUTH_FIELDS))

    def is_set_up(self) -> bool:
        """A service-account JSON or an access token is set (the project can come from the JSON)."""
        return bool(self.credentials_path.strip() or self.access_token.strip())


class GeminiLLMSettings(LLMModelSettings):
    """``gemini`` (AI Studio): a ``GOOGLE_API_KEY`` + model ids."""

    api_key: str = ""
    text_model: str = "gemini-3.6-flash"

    def is_set_up(self) -> bool:
        """An API key is set."""
        return bool(self.api_key.strip())


class OpenAICompatibleLLMSettings(LLMModelSettings):
    """``openai`` / ``openrouter`` / ``openai_compatible``: key + base URL + model ids."""

    api_key: str = ""
    base_url: str = ""
    text_model: str = "gpt-4o-mini"
    image_model: str = "gpt-image-1"
    embedding_model: str = "text-embedding-3-small"
    # Send a prompt's cacheable prefix as a marked content PART instead of one plain string, so
    # an Anthropic-family model behind OpenRouter caches it. Off by default because support is
    # per MODEL, not per endpoint: a model that rejects the array fails generation outright,
    # which is a far worse outcome than paying full price for the prefix.
    prompt_cache_control: bool = False
    # Ask for a schema-shaped answer via ``response_format``. Off by default for the same
    # reason as above: support is per MODEL on an aggregator, and a model that rejects the
    # envelope fails the call rather than ignoring it. Only K-note batching asks for JSON, and
    # it parses defensively either way — this makes the shape more likely, never required.
    json_output: bool = False

    def is_set_up(self) -> bool:
        """An API key is set."""
        return bool(self.api_key.strip())


class CustomEndpointLLMSettings(OpenAICompatibleLLMSettings):
    """One of the user's own endpoints (``[llm.custom.<label>]``): no image or embedding id.

    The inherited defaults are OpenAI's own ids, which is right for ``[llm.openai]`` and wrong
    for a server whose ids belong to whoever runs it. A new endpoint's Image model box showed
    ``gpt-image-1`` — a model no self-hosted server serves — and nothing on the card said the
    value came from a default rather than from the server. Empty says "not chosen yet", which
    is the truth, and nothing changes on the wire: with no image model the provider sends its
    own fallback, the same ``gpt-image-1``, and nothing consumes the embedding model yet.

    ``text_model`` keeps the inherited ``gpt-4o-mini``, deliberately. The hub always passes a
    table's text model to the provider, so an empty default would REACH the wire: an endpoint
    written by hand without one would stop sending the model it sent before and send none. A
    new endpoint is unaffected, because :meth:`ConfigRepository.add_custom_provider` writes an
    empty ``text_model`` of its own.
    """

    image_model: str = ""
    embedding_model: str = ""
    #: The speech-recognition model the endpoint serves at ``/audio/transcriptions``
    #: (omnia-infer's ``whisper-small.en``), ``""`` when none is chosen. Additive (ADR-010).
    stt_model: str = ""
    #: The TTS model the endpoint serves at ``/audio/speech`` (omnia-infer's ``kokoro-82m``,
    #: ``piper-<voice>``, ``viet-tts``), ``""`` when none is chosen. Additive (ADR-010, ADR-071).
    tts_model: str = ""
    #: Where omnia-infer runs each of the card's models (``cpu`` / ``gpu``; ``""``: not said, a
    #: server without per-model modes or not an omnia-infer). Additive (ADR-010, ADR-067).
    text_mode: str = ""
    image_mode: str = ""
    stt_mode: str = ""
    tts_mode: str = ""
    #: Where omnia-infer runs the sentence-vectors model chosen for this endpoint in
    #: ``[embeddings]`` (``""``: not said). Additive (ADR-010, ADR-071).
    embedding_mode: str = ""
    #: The model that reads the text in pictures at ``/v1/ocr`` (omnia-infer 1.6's
    #: ``pp-ocrv6-small``) and where it runs, ``""`` when none is chosen. Additive (ADR-010,
    #: ADR-148).
    ocr_model: str = ""
    ocr_mode: str = ""
    #: The model that tells speech from noise at ``/v1/audio/activity`` (omnia-infer 1.7's
    #: ``silero-vad``) and where it runs, ``""`` when none is chosen. Additive (ADR-010,
    #: ADR-149).
    vad_model: str = ""
    vad_mode: str = ""
    #: Legacy, read only: an older build's separate admin key (no longer written; the card
    #: has ONE key, and the server says what it may do). Kept so a synced value still loads.
    admin_token: str = ""
    #: The pick this card sent and has not settled yet: ``"<job id>|<kinds, comma-joined>"``,
    #: ``""`` when none. Kept on the card (per machine, ADR-010 additive) so a pick still
    #: downloading when Anki closes is written onto the card when the card next reads its job.
    pending_pick: str = ""
    #: Labels this endpoint had before a rename, each still a valid ``custom:<label>`` id: a
    #: preset or a Smart Notes field in the synced collection may pin it (ADR-010/ADR-022).
    former_labels: list[str] = Field(default_factory=list)
    #: The local runtime that serves this endpoint: ``"omnia_infer"`` (or 0.3's ``"omnia_llm"``)
    #: on an endpoint an older build registered for it (ADR-049), ``""`` otherwise. No longer
    #: written (ADR-068): an endpoint the learner adds at the runtime's address is recognised
    #: by that address. Calls to a runtime-served endpoint first ask that runtime to be up.
    runtime: str = ""

    # pydantic v1's root_validator is untyped, so mypy calls the decorated method untyped.
    @root_validator(pre=True)  # type: ignore[misc]
    @classmethod
    def _legacy_admin_key(cls, values: dict[str, Any]) -> dict[str, Any]:
        """Read an older build's admin key as THE key when the card has no API key."""
        # Synced config (ADR-010): a card saved with only an admin key keeps its access.
        if values.get("admin_token") and not str(values.get("api_key") or "").strip():
            return {**values, "api_key": values["admin_token"]}
        return values

    def is_set_up(self) -> bool:
        """A Base URL is set: a server of the user's own may not check any key."""
        return bool(self.base_url.strip())


class LegacyEndpointLLMSettings(OpenAICompatibleLLMSettings):
    """``[llm.openai_compatible]``, the retired single self-hosted slot (ADR-022).

    Still read, because an older build on this machine and a Smart Notes field pinned to the
    slot's id in the synced collection both rely on it; no longer offered anywhere. Its model
    defaults stay OpenAI's, since those are what an existing slot has always resolved to.

    ``moved_to`` is the label of the endpoint this machine converted the slot into, ``""``
    until it has. It is what makes the move happen once, and what the retired id resolves
    through (:meth:`LLMSettings.canonical_provider`).
    """

    moved_to: str = ""

    def is_set_up(self) -> bool:
        """A Base URL is set, as for a named endpoint."""
        return bool(self.base_url.strip())


#: The retired single slot's provider id. Still REGISTERED — every named endpoint is built
#: through it — and still a valid pin, resolved as an alias of the endpoint it moved to.
LEGACY_ENDPOINT_PROVIDER = "openai_compatible"

#: What a configured slot is called once it is a named endpoint (``Self-hosted 2`` on a clash).
LEGACY_ENDPOINT_LABEL = "Self-hosted"


def label_in_use(labels: Iterable[str], label: str) -> bool:
    """Whether ``label`` already names one of ``labels``, compared case-insensitively.

    Case-INSENSITIVE, because the credential file is what has to stay distinct and the two
    filesystems this ships to — APFS and NTFS — are case-insensitive by default. TOML keys are
    not, so `gpu` and `GPU` are two endpoints in the config and one file on disk: the second
    key silently overwrites the first, and removing either one shreds the other's credential.
    Two endpoints that cannot hold separate keys on the user's own machine ARE one endpoint, so
    this is the honest reading of "already in use" rather than an extra restriction.

    Encoding the case into the filename instead would work, but it would keep a pair of
    near-identical cards in the UI that no one can tell apart. CI's Linux leg is
    case-sensitive, which is why this passed — the same blind spot that hid the colon.
    """
    folded = label.casefold()
    return any(name.casefold() == folded for name in labels)


#: Prefix marking a provider name as one of the user's own endpoints rather than a built-in.
#:
#: A prefix rather than a bare name so a custom endpoint can never shadow — or be shadowed by —
#: a shipped provider. Somebody naming theirs "gemini" gets ``custom:gemini``, which resolves to
#: their server and leaves the real one alone.
CUSTOM_PREFIX = "custom:"


def custom_provider_name(label: str) -> str:
    """The provider id for a user endpoint labelled ``label``."""
    return f"{CUSTOM_PREFIX}{label}"


def custom_provider_label(provider: str) -> str:
    """The label inside a custom provider id, or ``""`` when it is not one."""
    return provider[len(CUSTOM_PREFIX) :] if provider.startswith(CUSTOM_PREFIX) else ""


class LLMSettings(PersistedModel):
    """LLM provider selection + per-provider config (one subsection per provider).

    ``provider`` selects the active subsection; :meth:`active` returns it (or None for an
    unknown name, so the factory raises the clear "unknown provider" error lazily rather
    than bricking config load).

    Beyond the shipped subsections there is ``custom``: any number of the user's own
    OpenAI-compatible endpoints, each keyed by a label they choose. They are configured
    instances of one provider rather than new provider types — which is why they need no
    registration, no class, and no code: a self-hosted vLLM and a colleague's server differ by
    a URL, not by a protocol.
    """

    provider: str = "gemini_vertex"
    gemini_vertex: GeminiVertexLLMSettings = Field(
        default_factory=GeminiVertexLLMSettings
    )
    gemini: GeminiLLMSettings = Field(default_factory=GeminiLLMSettings)
    openai: OpenAICompatibleLLMSettings = Field(
        default_factory=lambda: OpenAICompatibleLLMSettings(
            base_url="https://api.openai.com/v1"
        )
    )
    openrouter: OpenAICompatibleLLMSettings = Field(
        default_factory=lambda: OpenAICompatibleLLMSettings(
            base_url="https://openrouter.ai/api/v1", text_model="openai/gpt-4o-mini"
        )
    )
    openai_compatible: LegacyEndpointLLMSettings = Field(
        default_factory=LegacyEndpointLLMSettings
    )
    #: The user's own endpoints, ``{label: settings}``. Lives in ``providers.toml``, which does
    #: NOT sync — so adding one cannot reach another device and cannot break an older build.
    custom: dict[str, CustomEndpointLLMSettings] = Field(default_factory=dict)

    def canonical_provider(self, provider: str) -> str:
        """The provider id ``provider`` resolves to: the endpoint the retired slot moved to.

        ``openai_compatible`` stays a valid id after its slot became a named endpoint, because
        a Smart Notes field in the SYNCED collection may pin it and nothing rewrites the
        collection on its own (ADR-022). Resolving it here, where it is consumed, keeps the
        stored value verbatim — ADR-010's rule for a value this build no longer offers.

        Once moved, it is the endpoint's id even after that endpoint is removed: a pin then
        reports the endpoint as unknown rather than quietly falling back to a slot the user can
        no longer see, so a removal stays removed. Anything else is returned unchanged.
        """
        moved_to = self.openai_compatible.moved_to
        if provider == LEGACY_ENDPOINT_PROVIDER and moved_to:
            return custom_provider_name(moved_to)
        label = custom_provider_label(provider)
        if label and label not in self.custom:
            # A label an endpoint had before it was renamed (omnia-llm's "omnia-llm (local)"
            # became "omnia-infer (local)"): the same rule, for the same synced pins.
            for current, endpoint in self.custom.items():
                if label_in_use(endpoint.former_labels, label):
                    return custom_provider_name(current)
        return provider

    def subsection(self, provider: str) -> Optional[BaseModel]:
        """The settings for ``provider``, shipped or custom, or None when there are none.

        The single place that understands :data:`CUSTOM_PREFIX`. Everything else asks this and
        stays unaware that a provider name can mean "a configured instance" rather than "a
        registered class". It resolves the retired slot's id first, which is how ``active()``,
        the Keys cards and the catalog see a moved slot as its endpoint with no code of their
        own.
        """
        provider = self.canonical_provider(provider)
        label = custom_provider_label(provider)
        if label:
            return self.custom.get(label)
        sub = getattr(self, provider, None)
        return sub if isinstance(sub, BaseModel) else None

    def custom_providers(self) -> list[str]:
        """Every configured endpoint's provider id, in the order they were added."""
        return [custom_provider_name(label) for label in self.custom]

    #: The field of an endpoint's table that names its model of each kind.
    #: Translation runs the text model (ADR-176): it has no row of its own.
    _ENDPOINT_MODEL_FIELDS: ClassVar[dict[str, str]] = {
        "text": "text_model",
        "translate": "text_model",
        "image": "image_model",
        "stt": "stt_model",
        "tts": "tts_model",
        "embeddings": "embedding_model",
        "ocr": "ocr_model",
        "vad": "vad_model",
    }

    def endpoint_models(self, provider: str, kind: str) -> list[str]:
        """The models endpoint ``provider`` serves for ``kind``, as its card names them.

        For ``stt`` that is the speech model chosen on the card in Keys (on omnia-infer,
        choosing it there is what made the server fetch and load it). Empty for a provider
        that is not an endpoint, or names none.
        """
        field = self._ENDPOINT_MODEL_FIELDS.get(kind, "")
        if not field or not custom_provider_label(self.canonical_provider(provider)):
            return []
        model = str(getattr(self.subsection(provider), field, "") or "")
        return [model] if model else []

    def active(self) -> Optional[BaseModel]:
        """Return the settings subsection for the selected ``provider`` (None if unknown)."""
        return self.subsection(self.provider)

    def is_set_up(self, provider: str) -> bool:
        """Whether ``provider`` (shipped or an endpoint) has the credentials a call needs."""
        sub = self.subsection(provider)
        return bool(sub is not None and getattr(sub, "is_set_up", lambda: True)())


# --- TTS provider settings ------------------------------------------------------------
# Same per-provider shape as [llm]: ``provider`` selects the active [tts.<provider>]
# subsection. Unlike the LLM models, TTS providers don't share a common field set (gTTS uses
# lang/tld; openai a key/voice), so each has its own subsection — except the openai family,
# which reuses one model exactly as the LLM side does. The local engines (piper, kokoro,
# viettts) moved into omnia-infer (§5.1): a choice naming one of their ids is translated on
# read (:class:`~omnia.core.intelligence.providers.infer.legacy_choices.LegacyChoiceTranslator`), and their
# OLD raw settings (``[tts.piper]``…) are read untyped there rather than through a subsection
# here — the typed models are gone, but a stored section still parses (ADR-010).
class GoogleTranslateTTSSettings(PersistedModel):
    """``google_translate`` (free, no key, gTTS-style)."""

    lang: str = "en"
    tld: str = "com"  # domain ("com.vn" nudges a Vietnamese accent)


class OpenAICompatibleTTSSettings(PersistedModel):
    """``openai`` / ``openrouter`` / ``openai_compatible`` — POSTs ``/audio/speech``."""

    api_key: str = ""
    base_url: str = ""
    model: str = "gpt-4o-mini-tts"
    voice: str = "alloy"

    def is_set_up(self) -> bool:
        """An API key is set: no 🔑 Keys card sets one, so only a hand-edited file does."""
        return bool(self.api_key.strip())


class GoogleCloudTTSSettings(PersistedModel):
    """``google_cloud`` — reuses the Google service-account auth from ``[llm.gemini_vertex]``."""

    lang: str = "en"
    voice: str = ""
    language_code: str = ""  # BCP-47 override (e.g. "vi-VN")
    speaking_rate: float = 1.0


class EdgeTTSSettings(PersistedModel):
    """``edge_tts`` — Microsoft Edge online neural voices (free, keyless; pure-stdlib client)."""

    lang: str = "en"
    voice: str = ""  # e.g. "vi-VN-HoaiMyNeural"


class TTSSettings(PersistedModel):
    """TTS provider selection + per-provider config (one subsection per provider).

    ``provider`` selects the active subsection; :meth:`active` returns it (or None if unknown,
    so the factory raises the clear "unknown provider" error lazily). google_cloud reuses the
    Google auth from ``[llm.gemini_vertex]`` (bridged by the ProviderHub).
    """

    provider: str = "google_translate"
    #: How fast every generated voice speaks, ``1.0`` being the voice's natural pace. The
    #: default for the whole add-on; a Smart Notes field may override it. Lives here rather
    #: than in the collection blob because it is provider config (``providers.toml``), so
    #: changing it costs no ADR-010 compatibility risk on devices running older releases.
    speed: float = TTS_NORMAL_SPEED
    #: The voice of Omnia's default when that default is one of the learner's endpoints
    #: (``custom:<label>``): its own section lives under ``[llm.custom.<label>]`` and holds
    #: its Sound model, so the default's voice is kept beside the choice, as ``[stt]
    #: endpoint_model`` is. Additive (ADR-010).
    endpoint_voice: str = ""
    #: The TTS model of that default (Provider → Model → Voice), ``""``: the card's own Sound
    #: model. Additive (ADR-010).
    endpoint_model: str = ""
    #: Where that endpoint runs ``endpoint_model`` (``cpu`` / ``gpu``; ``""``: the server's own
    #: choice), sent as each request's ``X-Omnia-Mode``. Additive (ADR-010, ADR-067).
    endpoint_mode: str = ""
    #: Omnia's default voice is Auto-detect: each text in the voice ``auto_voices`` maps its
    #: language to, whatever voice the provider keeps. Additive (ADR-010).
    auto_detect_voice: bool = False
    google_translate: GoogleTranslateTTSSettings = Field(
        default_factory=GoogleTranslateTTSSettings
    )
    openai: OpenAICompatibleTTSSettings = Field(
        default_factory=lambda: OpenAICompatibleTTSSettings(
            base_url="https://api.openai.com/v1"
        )
    )
    openrouter: OpenAICompatibleTTSSettings = Field(
        default_factory=lambda: OpenAICompatibleTTSSettings(
            base_url="https://openrouter.ai/api/v1"
        )
    )
    openai_compatible: OpenAICompatibleTTSSettings = Field(
        default_factory=OpenAICompatibleTTSSettings
    )
    google_cloud: GoogleCloudTTSSettings = Field(default_factory=GoogleCloudTTSSettings)
    edge_tts: EdgeTTSSettings = Field(default_factory=EdgeTTSSettings)
    # Global, cross-provider "Auto-detect" map: an ISO-639-1 language code → "provider:voice"
    # (e.g. {"ja": "edge_tts:ja-JP-NanamiNeural"}). A sound field on Auto-detect resolves its
    # voice through this table, so each language points at a provider+voice that serves it.
    auto_voices: dict[str, str] = Field(default_factory=dict)

    def active(self) -> Optional[BaseModel]:
        """Return the settings subsection for the selected ``provider`` (None if unknown)."""
        sub = getattr(self, self.provider, None)
        return sub if isinstance(sub, BaseModel) else None


# --- STT provider settings ------------------------------------------------------------
# Same per-provider shape as [tts]: ``provider`` selects the active [stt.<provider>]
# subsection. A feature may name another provider per request (Voice Answer does, from its own
# settings); these subsections are where each provider's credentials and defaults live.
class OpenAICompatibleSTTSettings(PersistedModel):
    """``openai`` / ``openai_compatible`` — POSTs ``/audio/transcriptions`` (multipart)."""

    api_key: str = ""
    base_url: str = ""
    model: str = "whisper-1"

    def is_set_up(self) -> bool:
        """An API key is set: no 🔑 Keys card sets one, so only a hand-edited file does."""
        return bool(self.api_key.strip())


class GroqSTTSettings(PersistedModel):
    """``groq`` — Groq's own Whisper endpoint (``whisper-large-v3``/``-turbo``)."""

    api_key: str = ""
    model: str = "whisper-large-v3-turbo"

    def is_set_up(self) -> bool:
        """An API key is set."""
        return bool(self.api_key.strip())


class STTSettings(PersistedModel):
    """Speech-to-text provider selection + per-provider config (one subsection per provider).

    Lives in ``providers.toml`` beside ``[llm]``/``[tts]``, never in the synced collection: the
    subsections can hold an API key. ``provider`` is ``""`` on a fresh install (ADR-075, D5):
    every local engine moved into omnia-infer (§5.1), so there is no implicit default (D2) — the
    Speech recognition tab points at installing it, or a cloud provider.
    """

    provider: str = ""
    # The model asked of an endpoint of the user's own (``provider = "custom:<label>"``) when it
    # is the default: the endpoint's own section lives under ``[llm.custom.<label>]`` and holds
    # no speech model. "" is the endpoint's own default.
    endpoint_model: str = ""
    #: Where that endpoint runs ``endpoint_model`` (``cpu`` / ``gpu``; ``""``: the server's own
    #: choice). Additive (ADR-067).
    endpoint_mode: str = ""
    openai: OpenAICompatibleSTTSettings = Field(
        default_factory=lambda: OpenAICompatibleSTTSettings(
            base_url="https://api.openai.com/v1"
        )
    )
    openai_compatible: OpenAICompatibleSTTSettings = Field(
        default_factory=OpenAICompatibleSTTSettings
    )
    groq: GroqSTTSettings = Field(default_factory=GroqSTTSettings)

    def active(self) -> Optional[BaseModel]:
        """Return the settings subsection for the selected ``provider`` (None if unknown)."""
        sub = getattr(self, self.provider, None)
        return sub if isinstance(sub, BaseModel) else None

    def default_model(self) -> str:
        """The model of the default provider: its subsection's, or an endpoint's own setting."""
        if custom_provider_label(self.provider):
            return self.endpoint_model
        return str(getattr(self.active(), "model", "") or "")


class EmbeddingSettings(PersistedModel):
    """Sentence embedding (ADR-071): which endpoint serves ``/v1/embeddings``, and its model.

    There is no shipped embeddings provider (D2, "no implicit local provider"): the only valid
    ``provider`` is one of the user's own endpoints (``custom:<label>``), or ``""`` when none is
    chosen yet — a fresh install, or one with no omnia-infer endpoint added. With no provider
    chosen, :meth:`~omnia.core.intelligence.providers.hub.ProviderHub.embedder` falls back to THIS computer's
    omnia-infer endpoint (when the learner has added one) and the Sentence embedding model picked
    on its card; an empty ``model`` (or ``mode``) is the endpoint card's own.
    """

    provider: str = ""
    model: str = ""
    #: Where that endpoint runs ``model`` (``cpu`` / ``gpu``; ``""``: the server's own choice).
    mode: str = ""

    def is_set_up(self) -> bool:
        """A provider (an endpoint) is chosen."""
        return bool(self.provider.strip())


#: The top-level sections that hold provider settings. They can hold credentials, so they live
#: in ``providers.toml`` (never the synced collection) and never travel with Sync. ONE constant,
#: read by every place that has to tell them apart: a list kept in four modules once went stale
#: in two of them when ``stt`` arrived.
PROVIDER_SECTIONS: frozenset[str] = frozenset({"llm", "tts", "stt", "embeddings"})


# --- top-level --------------------------------------------------------------------------
class PluginToggle(PersistedModel):
    """Whether a plugin is enabled."""

    enabled: bool = False


class OmniaConfig(PersistedModel):
    """The validated CORE configuration (the cross-cutting, non-plugin sections).

    Only the core seams are typed here: ``log_level``, the plugin enable-map, and the
    ``llm``/``tts``/``stt`` provider settings. The per-feature sections (``[auto_flip]``,
    ``[answer_grading]``, …) are validated separately by each plugin's own ``config_model``
    via :meth:`~omnia.core.components.config.repository.ConfigRepository.feature_settings`, so this core
    model never imports ``omnia.plugins``. Being a ``PersistedModel`` (``extra = "allow"``)
    lets those plugin sections — and any key a NEWER Omnia added — ride along on the merged
    dict without tripping validation.
    """

    log_level: str = "INFO"
    plugins: dict[str, PluginToggle] = Field(default_factory=dict)

    llm: LLMSettings = Field(default_factory=LLMSettings)
    tts: TTSSettings = Field(default_factory=TTSSettings)
    stt: STTSettings = Field(default_factory=STTSettings)
    #: Sentence embedding (ADR-071); additive (ADR-010), so an older Omnia syncing sees nothing new.
    embeddings: EmbeddingSettings = Field(default_factory=EmbeddingSettings)
