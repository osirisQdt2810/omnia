"""The TTS voice catalog: the languages, the engines offered, and every engine's voices.

Each engine declares its own curated voices on its class (:attr:`TTSProvider.CURATED_VOICES`)
and exposes them polymorphically via :meth:`TTSProvider.list_voices`. :func:`voices_for` /
:func:`refresh_voices` aggregate across the registered engines, so the settings catalog/GUI never
import a concrete engine. Re-exported by :mod:`omnia.core.intelligence.providers.tts`.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from omnia.core.intelligence.providers.tts.provider import TTSVoice
from omnia.core.intelligence.providers.tts.registry import TTS_REGISTRY
from omnia.core.language.i18n import Text

if TYPE_CHECKING:
    from omnia.core.system.network.transport import HttpClient

# TTS providers offered for sound generation (free/offline first; cloud after). A local voice
# (piper, kokoro, viettts, §5.1) now runs in omnia-infer, reached like any other endpoint
# (custom:<label>), never by one of these fixed ids.
TTS_PROVIDERS: list[str] = [
    "edge_tts",
    "google_cloud",
    "google_translate",
]

# TTS providers with NO named voices that nonetheless serve ANY language (keyless, free): they
# contribute a synthetic per-language Auto-detect option (an empty voice — the provider uses
# the language directly).
_LANGUAGE_ONLY_TTS_PROVIDERS: tuple[str, ...] = ("google_translate",)

# The languages the global "Auto-detect voices" editor lists, each ``{label, code}`` where
# ``code`` is the ISO 639-1 code. A broad set so a detected language usually has a row to map;
# there is no per-field Language picker (a voice fixes the language, else the engine
# auto-detects and resolves through [tts.auto_voices]). Each ``label`` is a
# :class:`~omnia.core.language.i18n.Text`: the English name, carrying its Vietnamese.
LANGUAGES: list[dict[str, str]] = [
    {"code": "ar", "label": Text("Arabic", "Tiếng Ả Rập")},
    {"code": "bn", "label": Text("Bengali", "Tiếng Bengal")},
    {"code": "bg", "label": Text("Bulgarian", "Tiếng Bulgaria")},
    {"code": "ca", "label": Text("Catalan", "Tiếng Catalan")},
    {"code": "zh", "label": Text("Chinese", "Tiếng Trung")},
    {"code": "hr", "label": Text("Croatian", "Tiếng Croatia")},
    {"code": "cs", "label": Text("Czech", "Tiếng Séc")},
    {"code": "da", "label": Text("Danish", "Tiếng Đan Mạch")},
    {"code": "nl", "label": Text("Dutch", "Tiếng Hà Lan")},
    {"code": "en", "label": Text("English", "Tiếng Anh")},
    {"code": "fi", "label": Text("Finnish", "Tiếng Phần Lan")},
    {"code": "fr", "label": Text("French", "Tiếng Pháp")},
    {"code": "de", "label": Text("German", "Tiếng Đức")},
    {"code": "el", "label": Text("Greek", "Tiếng Hy Lạp")},
    {"code": "he", "label": Text("Hebrew", "Tiếng Do Thái")},
    {"code": "hi", "label": Text("Hindi", "Tiếng Hindi")},
    {"code": "hu", "label": Text("Hungarian", "Tiếng Hungary")},
    {"code": "id", "label": Text("Indonesian", "Tiếng Indonesia")},
    {"code": "it", "label": Text("Italian", "Tiếng Ý")},
    {"code": "ja", "label": Text("Japanese", "Tiếng Nhật")},
    {"code": "ko", "label": Text("Korean", "Tiếng Hàn")},
    {"code": "ms", "label": Text("Malay", "Tiếng Mã Lai")},
    {"code": "no", "label": Text("Norwegian", "Tiếng Na Uy")},
    {"code": "fa", "label": Text("Persian", "Tiếng Ba Tư")},
    {"code": "pl", "label": Text("Polish", "Tiếng Ba Lan")},
    {"code": "pt", "label": Text("Portuguese", "Tiếng Bồ Đào Nha")},
    {"code": "ro", "label": Text("Romanian", "Tiếng Romania")},
    {"code": "ru", "label": Text("Russian", "Tiếng Nga")},
    {"code": "sk", "label": Text("Slovak", "Tiếng Slovakia")},
    {"code": "es", "label": Text("Spanish", "Tiếng Tây Ban Nha")},
    {"code": "sv", "label": Text("Swedish", "Tiếng Thụy Điển")},
    {"code": "ta", "label": Text("Tamil", "Tiếng Tamil")},
    {"code": "te", "label": Text("Telugu", "Tiếng Telugu")},
    {"code": "th", "label": Text("Thai", "Tiếng Thái")},
    {"code": "tr", "label": Text("Turkish", "Tiếng Thổ Nhĩ Kỳ")},
    {"code": "uk", "label": Text("Ukrainian", "Tiếng Ukraina")},
    {"code": "vi", "label": Text("Vietnamese", "Tiếng Việt")},
]


def _group_by_provider(voices: list[TTSVoice]) -> dict[str, list[TTSVoice]]:
    """Group voices by their own ``provider`` tag (keeps the catalog's historical keys).

    A voice's ``provider`` field is its catalog key (e.g. the OpenAI-compatible class tags its
    voices ``"openai"``), so the aggregated map is keyed the same way the GUI/config expect.
    """
    grouped: dict[str, list[TTSVoice]] = {}
    for voice in voices:
        grouped.setdefault(voice.provider, []).append(voice)
    return grouped


def aggregated_voices(
    http: Optional[HttpClient] = None, *, refresh: bool = False
) -> dict[str, list[TTSVoice]]:
    """Aggregate every provider's voices into ``{provider: [TTSVoice, ...]}``.

    Calls :meth:`TTSProvider.list_voices` on each provider class. With ``refresh`` the
    fetch-capable providers (e.g. edge_tts) fetch + merge their live list; the rest return their
    curated seed. Offline-safe: ``refresh=False`` never touches the network.

    Args:
        http: HTTP client for live fetches (only used when ``refresh`` is set).
        refresh: Fetch the live list from fetch-capable providers when True.

    Returns:
        The aggregated voice map, keyed by each voice's ``provider`` tag.
    """
    all_voices: list[TTSVoice] = []
    # Read the distinct classes from the registry so voice listing stays in lockstep with what
    # can be built, without instantiating anything (curated voices are class-level).
    for cls in TTS_REGISTRY.classes():
        all_voices.extend(cls.list_voices(http, refresh=refresh))
    return _group_by_provider(all_voices)


def voices_for(provider: str) -> list[TTSVoice]:
    """Return the curated voices for a TTS ``provider`` (empty when not enumerable offline)."""
    return list(aggregated_voices().get(provider, []))


def offered_voices(provider: str) -> list[TTSVoice]:
    """The voices of ``provider`` a voice picker offers: the curated ones, then its
    :attr:`~.provider.TTSProvider.MORE_VOICES`."""
    more = [v for cls in TTS_REGISTRY.classes() for v in cls.MORE_VOICES]
    return [*voices_for(provider), *(v for v in more if v.provider == provider)]


def tts_models(provider: str) -> tuple[str, ...]:
    """The TTS models a cloud ``provider`` speaks with: the models its curated voices name
    (OpenAI's ``gpt-4o-mini-tts``), in their order; ``("",)`` — its one, unnamed model — for a
    provider whose voices name none (Edge, Google). The Model level of a Sound picker
    (Provider → Model → Voice) lists these.
    """
    found = list(dict.fromkeys(v.model for v in voices_for(provider) if v.model))
    return tuple(found) or ("",)


def refresh_voices(http: Optional[HttpClient] = None) -> dict[str, list[TTSVoice]]:
    """Rebuild the aggregated voice map, fetching the live list from fetch-capable providers.

    Network I/O (the fetch-capable providers) — run it off the Qt main thread. Provider-agnostic:
    callers never name a concrete provider; each provider decides whether it can fetch.
    """
    return aggregated_voices(http, refresh=True)
