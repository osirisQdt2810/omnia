"""Pure helpers behind the AI settings window: usage rows, central defaults, keys, credit.

No Anki imports. Everything here is about the PROVIDERS a profile has configured, not about
any one feature that calls them, which is why it lives in ``core``: Smart Notes, Phrase Check
and every later AI feature read the same ``[llm]`` / ``[tts]`` settings, and the window that
edits them belongs to none of them.

* :func:`central_models` — the central default (provider, model) per kind, as the usage
  recorder names them, so an unconfigured profile still lists something.
* :func:`merge_usage` — left-joins a kind's models with the self-tracked usage rows
  (:meth:`~omnia.core.providers.usage.JsonUsageRecorder.snapshot`), keeping ad-hoc rows too.
* :func:`default_models` — the central default picker's current values.
* :func:`feature_preset_cards` / :func:`stt_options` — the Per feature subtab: each AI
  feature's own provider and model per kind (ADR-034), and the speech-to-text choices.
* :func:`key_cards` / :data:`KEY_CARD_SPECS` — the 🔑 Keys cards: one per credentialed
  provider we ship, plus one per endpoint the user added.
* :func:`credit_note` — the honest one-liner for a provider whose quota no API key can read.

A feature that knows which models IT uses (Smart Notes walks its per-field rules) starts from
:func:`central_models` and adds its own rows; core never learns what a feature is.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING, Any

from omnia.core.ai_presets import OMNIA_AI_CONSUMERS, AINeed, AIPreset
from omnia.core.i18n import Text, tr

if TYPE_CHECKING:
    from omnia.core.config.models import LLMSettings, STTSettings, TTSSettings

#: One JSON-shaped row or card handed to the page. ``Any`` because the values are whatever the
#: page renders (names, counts, timestamps, nested field lists), checked by the tests that pin
#: each payload's keys rather than by a type the page could not read anyway.
Row = dict[str, Any]


def llm_default_model(llm: LLMSettings, kind: str) -> str:
    """The active LLM subsection's model id for ``kind`` (text/image), or "" when none."""
    active = llm.active()
    if active is None:
        return ""
    field = "text_model" if kind == "text" else "image_model"
    return str(getattr(active, field, "") or "")


def canonical_llm_provider(provider: str) -> str:
    """Map a config LLM provider id to the provider CLASS name the usage recorder stores.

    The recorder writes each row under ``provider.name`` (a class attribute), so all three
    OpenAI-family config ids (openai / openrouter / openai_compatible) collapse to
    ``"openai_compatible"``. Normalizing the models-in-use join key to that same class name is
    what lets :func:`merge_usage`'s left-join actually attach the recorded counts. An unknown
    id passes through unchanged.

    A user's own endpoint is an openai-compatible one under a name they chose, so it resolves
    through the same class — the registry does not know the name. Without that the usage table
    showed a ``custom:gpu`` row with zero calls beside an ``openai_compatible`` row carrying
    the counts those very calls had made.
    """
    from omnia.core.config.models import custom_provider_label
    from omnia.core.providers.llm.registry import get_llm

    cls = get_llm("openai_compatible" if custom_provider_label(provider) else provider)
    return cls.name if cls is not None else provider


def central_models(llm: LLMSettings, tts: TTSSettings) -> dict[str, list[Row]]:
    """The central default (provider, model) per kind, as the usage recorder names them.

    Always listed, so a profile no feature has configured yet still shows a row per kind. LLM
    providers are normalized to the class name the recorder stores (see
    :func:`canonical_llm_provider`) so the usage left-join matches; TTS provider ids already
    match their class name.

    Returns:
        ``{"text": [{provider, model}], "image": [...], "sound": [...]}`` — one entry each;
        an unset model (or the sound default, which has no single voice) reads ``"(default)"``.
    """
    provider = canonical_llm_provider(llm.provider)
    return {
        "text": [
            {
                "provider": provider,
                "model": llm_default_model(llm, "text") or "(default)",
            }
        ],
        "image": [
            {
                "provider": provider,
                "model": llm_default_model(llm, "image") or "(default)",
            }
        ],
        "sound": [{"provider": tts.provider, "model": "(default)"}],
    }


def merge_usage(models: list[Row], usage_rows: list[Row], kind: str) -> list[Row]:
    """Left-join ``models`` (a kind's models-in-use) with the recorded ``usage_rows``.

    Each model gets ``calls`` / ``in_chars`` / ``out_chars`` / ``last_used_ts`` attached
    from the matching usage row (provider + model), defaulting to 0 / None when unrecorded.
    Any usage row for ``kind`` whose (provider, model) isn't in ``models`` is appended too,
    so ad-hoc usage (e.g. a one-off playground test) still shows.

    Args:
        models: The kind's models-in-use (``{provider, model}`` entries).
        usage_rows: All recorded usage rows (the recorder snapshot).
        kind: The usage kind to join on ("text" / "image" / "sound").

    Returns:
        One row per configured model plus any extra recorded rows, each with usage counts.
    """
    by_key = {
        (row.get("provider", ""), row.get("model", "")): row
        for row in usage_rows
        if row.get("kind") == kind
    }
    merged: list[Row] = []
    matched: set[tuple[str, str]] = set()
    for entry in models:
        key = (entry["provider"], entry["model"])
        matched.add(key)
        merged.append(_with_usage(entry["provider"], entry["model"], by_key.get(key)))
    for (provider, model), row in by_key.items():
        if (provider, model) not in matched:
            merged.append(_with_usage(provider, model, row))
    return merged


def _with_usage(provider: str, model: str, row: Row | None) -> Row:
    """A merged row: the (provider, model) plus usage counts from ``row`` (0/None if absent)."""
    return {
        "provider": provider,
        "model": model,
        "calls": int(row.get("calls", 0)) if row else 0,
        "in_chars": int(row.get("in_chars", 0)) if row else 0,
        "out_chars": int(row.get("out_chars", 0)) if row else 0,
        "in_tokens": int(row.get("in_tokens", 0)) if row else 0,
        "out_tokens": int(row.get("out_tokens", 0)) if row else 0,
        "last_used_ts": row.get("last_used_ts") if row else None,
    }


# --- default-model picker --------------------------------------------------------------
def default_models(
    llm: LLMSettings, tts: TTSSettings, stt: STTSettings
) -> dict[str, Row]:
    """Return the central default (provider, model) per kind, for the default picker.

    These central defaults are Omnia's default: what every AI feature not given its own choice
    under Per feature reaches (ADR-034). ``text``/``image`` read the active LLM provider + its
    text/image model; ``sound`` reads the active TTS provider + its voice (blank for a provider
    that has no voice, e.g. google_translate); ``stt`` reads the active speech-to-text provider
    + its model.

    Returns:
        ``{"text": {provider, model}, "image": {...}, "sound": {...}, "stt": {...}}`` where the
        sound ``model`` is the configured voice ("" = the provider's default).
    """
    stt_active = stt.active()
    return {
        "text": {"provider": llm.provider, "model": llm_default_model(llm, "text")},
        "image": {"provider": llm.provider, "model": llm_default_model(llm, "image")},
        "sound": {"provider": tts.provider, "model": _tts_default_voice(tts.active())},
        "stt": {
            "provider": stt.provider,
            "model": str(getattr(stt_active, "model", "") or ""),
        },
    }


def _tts_default_voice(tts_active: object | None) -> str:
    """The active TTS provider's stored selectable "voice", mirroring ``_tts_voice_field``.

    Reads the ``voice`` field for providers that have one (a blank voice stays blank — the
    provider's own built-in default), the ``.onnx`` ``model`` for piper (which has no named
    voice), and "" for a voice-less provider (google_translate). Preferring ``voice`` keeps a
    blank voice blank instead of leaking an unrelated ``model`` — e.g. viettts also carries an
    OpenAI-compat ``model="tts-1"`` that is not a voice.
    """
    if tts_active is None:
        return ""
    if hasattr(tts_active, "voice"):
        return str(tts_active.voice or "")
    if hasattr(tts_active, "model"):
        return str(tts_active.model or "")
    return ""


# --- Per feature (ADR-034) -------------------------------------------------------------
def stt_options() -> Row:
    """The speech-to-text picker's choices: every registered engine, and the local model sizes.

    Returns:
        ``{"providers": [...], "local": <the local engine>, "local_models": [...]}``.
    """
    from omnia.core.providers.stt import (
        LOCAL_STT_MODELS,
        LOCAL_STT_PROVIDER,
        available_stt_providers,
    )

    return {
        "providers": list(available_stt_providers()),
        "local": LOCAL_STT_PROVIDER,
        "local_models": list(LOCAL_STT_MODELS),
    }


def feature_preset_cards(repo: Any) -> list[Row]:
    """One card per AI consumer, for AI settings → Per feature.

    Omnia's own consumers come first (``OMNIA_AI_CONSUMERS``, ADR-048: always on, no usage
    line), then every registered feature that does AI work. Each lists its needs in the order
    it declares them, with what it does with each and its current choice: the stored one, else
    a feature's older setting translated on read (ADR-024), so a learner who pinned a model
    before presets finds it here as the starting point. Read through the registry, which lives
    in ``core``, so this never imports a plugin. The words are in Omnia's current language: the
    cards go straight to the page.

    Args:
        repo: The ``ConfigRepository`` (``ai_preset`` / ``is_enabled``); ``Any`` because only
            those two methods are read.

    Returns:
        ``[{id, name, usage, guide, enabled, needs: [{kind, purpose, provider, model}]}]``:
        the consumers, then the features in the settings list's order (``order``, then
        ``name``); ``guide`` is the guide folder, ``""`` when it names none.
    """
    from omnia.core.registry import get_registered

    cards: list[Row] = [
        {
            "id": consumer.id,
            "name": tr(consumer.name),
            "usage": "",
            "guide": consumer.guide,
            "enabled": True,
            "needs": _need_rows(consumer.needs, repo.ai_preset(consumer.id)),
        }
        for consumer in OMNIA_AI_CONSUMERS
    ]
    plugins = sorted(
        get_registered().items(), key=lambda item: (item[1].order, item[1].name)
    )
    for plugin_id, plugin_cls in plugins:
        if not plugin_cls.ai_needs:
            continue
        cards.append(
            {
                "id": plugin_id,
                "name": plugin_cls.name or plugin_id,
                "usage": tr(plugin_cls.usage),
                "guide": plugin_cls.guide,
                "enabled": bool(repo.is_enabled(plugin_id)),
                "needs": _need_rows(plugin_cls.ai_needs, repo.ai_preset(plugin_id)),
            }
        )
    return cards


def _need_rows(needs: Iterable[AINeed], preset: AIPreset) -> list[Row]:
    """A card's rows: each need with its purpose and the preset's current choice for it."""
    return [
        {
            "kind": need.kind,
            "purpose": tr(need.purpose),
            **preset.choice(need.kind).to_raw(),
        }
        for need in needs
    ]


# --- key / secret management (Keys subtab) ---------------------------------------------
#: The credentialed LLM providers the Keys subtab manages, in display order. Each spec lists
#: the editable credential fields (key, label, kind) and the honest credit story: only
#: OpenRouter exposes a live balance to an API key (``credit="live"`` → a real quota bar);
#: everyone else keeps quota in their own console (``credit="note"`` → an honest note, never a
#: fabricated bar). ``console`` is a [label, url] pair the page opens via the ``open_url`` op.
#: Every word a card shows is a :class:`~omnia.core.i18n.Text`; :func:`key_cards` resolves them.
KEY_CARD_SPECS: list[Row] = [
    {
        "id": "gemini",
        "label": "Gemini · AI Studio",
        "console": ["Google AI Studio", "https://aistudio.google.com/app/apikey"],
        "credit": "note",
        "note": Text(
            "No key-accessible quota — usage and limits live in Google AI Studio.",
            "API key không xem được hạn mức — mức dùng và giới hạn nằm trong Google AI Studio.",
        ),
        "fields": [("api_key", "API key", "secret", "")],
    },
    {
        "id": "gemini_vertex",
        "label": "Gemini · Vertex AI",
        "console": [
            Text("Google Cloud Console", "Google Cloud Console"),
            "https://console.cloud.google.com/billing",
        ],
        "credit": "note",
        "note": Text(
            "Pay-as-you-go. The $300 free credit and quotas live in the GCP Console — "
            "they are not fetchable from a service-account key.",
            "Dùng bao nhiêu trả bấy nhiêu. 300 $ credit miễn phí và hạn mức nằm trong GCP "
            "Console — key của service account không đọc được chúng.",
        ),
        "fields": [
            (
                "project",
                Text("Project ID", "Project ID"),
                "text",
                Text(
                    "Read from the JSON if left blank", "Để trống thì đọc từ tệp JSON"
                ),
            ),
            ("location", Text("Location", "Vùng (location)"), "text", ""),
            (
                "credentials_path",
                Text("Service-account JSON", "JSON của service account"),
                "file",
                "",
            ),
            (
                "access_token",
                Text("Access token (optional)", "Access token (không bắt buộc)"),
                "secret",
                "",
            ),
        ],
    },
    {
        "id": "openrouter",
        "label": "OpenRouter",
        "console": [
            Text("OpenRouter credits", "Credit OpenRouter"),
            "https://openrouter.ai/settings/credits",
        ],
        "credit": "live",
        "note": "",
        "fields": [("api_key", "API key", "secret", "")],
    },
    # A server of your own is not a card here: each one is a named endpoint, drawn from the
    # config by `_custom_key_card_specs`. The single "Self-hosted / OpenAI-compatible" card that
    # used to stand for it was retired, and a configured one moved into an endpoint (ADR-022).
]


def _custom_key_card_specs(llm: LLMSettings) -> list[Row]:
    """One card spec per endpoint the user has added.

    Generated from the settings rather than listed as a constant, which is the whole difference
    between "a provider we ship" and "a provider you configured": there is no fixed set to
    enumerate, so the cards are whatever is in the config right now. That is also what makes a
    newly added endpoint appear in Keys immediately — the list is not a copy of anything.
    """
    specs: list[Row] = []
    from omnia.core.config.models import custom_provider_name

    for label, endpoint in llm.custom.items():
        specs.append(
            {
                "id": custom_provider_name(label),
                "label": label,
                # Nowhere to send them: it is their own endpoint. The link goes to the guide
                # for connecting one instead.
                "console": [
                    Text("How to connect one", "Cách kết nối"),
                    "https://github.com/osirisQdt2810/omnia/blob/main/docs/guidance/local-server/README.md",
                ],
                "credit": "note",
                "note": Text(
                    "Your own endpoint — no balance to read.",
                    "Endpoint của riêng bạn — không có số dư để đọc.",
                ),
                "fields": [
                    ("base_url", "Base URL", "text", "http://127.0.0.1:8721/v1"),
                    ("api_key", "API key", "secret", ""),
                    # Typed, not picked: the ids on a server of your own are whatever its
                    # operator named them, and a picker offering only the configured id could
                    # never set the first one. "model" is a text box the page can fill with
                    # what the endpoint lists (↻ Load models).
                    ("text_model", Text("Text model", "Model văn bản"), "model", ""),
                    ("image_model", Text("Image model", "Model ảnh"), "model", ""),
                    (
                        "stt_model",
                        Text("Speech model", "Model giọng nói"),
                        "model",
                        "",
                    ),
                    *_admin_field(endpoint),
                ],
                # Marks it removable: a shipped provider cannot be deleted, one you added can.
                "custom": True,
            }
        )
    return specs


def _admin_field(endpoint: object) -> list[tuple[str, Text, str, Text]]:
    """The admin-key field of an endpoint's card: none for one a local runtime serves (its own
    key is already an admin one), else optional — it lets the card change an omnia-infer
    server's mode and models."""
    if getattr(endpoint, "runtime", ""):
        return []
    return [
        (
            "admin_token",
            Text("Admin key (optional)", "Admin key (không bắt buộc)"),
            "secret",
            Text(
                "Lets this card change the server's models",
                "Để thẻ này đổi được model của server",
            ),
        )
    ]


def key_cards(llm: LLMSettings) -> list[Row]:
    """Build the Keys subtab cards: each managed LLM provider's credential fields + state.

    Pure: reads the current values from ``llm`` so the page can show (masked) and edit them.
    ``credit`` is ``"live"`` only for OpenRouter (a real balance is fetchable from its key);
    ``"note"`` flags a provider whose quota lives in its console (with an honest ``note``).
    Its words are in Omnia's current language: the cards go straight to the page.

    Returns:
        One card dict per managed provider:
        ``{id, label, console: [label, url], credit, note, active, fields: [{key, label,
        type, value}]}`` where ``type`` is ``secret`` / ``text`` / ``file`` / ``model`` (text the
        page can fill from the endpoint's own model list).
    """
    cards: list[Row] = []
    for spec in KEY_CARD_SPECS + _custom_key_card_specs(llm):
        sub = llm.subsection(spec["id"])
        fields = [
            {
                "key": key,
                "label": tr(label),
                "type": ftype,
                "value": str(getattr(sub, key, "") or ""),
                "placeholder": tr(placeholder),
            }
            for key, label, ftype, placeholder in spec["fields"]
        ]
        cards.append(
            {
                "id": spec["id"],
                "label": spec["label"],
                "console": [tr(spec["console"][0]), spec["console"][1]],
                "credit": spec["credit"],
                "note": tr(spec["note"]),
                "active": llm.provider == spec["id"],
                "custom": bool(spec.get("custom")),
                "fields": fields,
            }
        )
    return cards


# --- credit ----------------------------------------------------------------------------
# Honest per-provider note for when no credit/quota is fetchable via an API key. Only
# OpenRouter exposes a real balance; OpenAI deprecated its key billing API, and Google
# (AI Studio / Vertex) keeps quota in the Cloud Console (Vertex is pay-as-you-go — no
# prepaid credit). The free TTS providers have nothing to report.
_CREDIT_NOTES = {
    "openrouter": Text(
        "Couldn't reach OpenRouter for the balance — check the key / network.",
        "Không hỏi được số dư từ OpenRouter — hãy kiểm tra key / mạng.",
    ),
    "openai": Text(
        "OpenAI doesn't expose credit/quota to an API key — see platform.openai.com.",
        "OpenAI không cho API key xem credit/hạn mức — xem trên platform.openai.com.",
    ),
    "openai_compatible": Text(
        "This endpoint exposes no credit/quota API — see its dashboard.",
        "Endpoint này không có API xem credit/hạn mức — xem trên trang quản lý của nó.",
    ),
    "gemini": Text(
        "Gemini (AI Studio) has no key-accessible quota — see Google AI Studio / Cloud Console.",
        "Gemini (AI Studio) không cho key xem hạn mức — xem trong Google AI Studio / Cloud "
        "Console.",
    ),
    "gemini_vertex": Text(
        "Vertex AI is pay-as-you-go (no prepaid credit); quota lives in the GCP Console.",
        "Vertex AI dùng bao nhiêu trả bấy nhiêu (không có credit trả trước); hạn mức nằm "
        "trong GCP Console.",
    ),
}
_NO_CREDIT_API = Text(
    "This provider exposes no credit/quota API — check its console.",
    "Nhà cung cấp này không có API xem credit/hạn mức — hãy xem trong trang quản lý của nó.",
)


def credit_note(provider: str) -> str:
    """An honest one-liner explaining why a provider shows no fetchable credit/quota.

    In Omnia's current language: it goes straight into a page payload.
    """
    return tr(_CREDIT_NOTES.get(provider, _NO_CREDIT_API))
