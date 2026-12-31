"""Pure helpers behind the AI settings window: usage rows, central defaults, keys, credit.

No Anki imports. It is about the PROVIDERS a profile configured, not any feature calling them,
hence ``core``: Smart Notes, Phrase Check and every later AI feature read the same ``[llm]`` /
``[tts]`` settings, and the window that edits them belongs to none of them.

* :func:`central_models` — the central default (provider, model, voice) per kind, as the usage
  recorder names them, so an unconfigured profile still lists something; :func:`llm_row` and
  :func:`sound_row` make one such row of any choice.
* :func:`merge_usage` — left-joins a kind's models with the self-tracked usage rows
  (``JsonUsageRecorder.snapshot``), keeping ad-hoc rows too and reading an older build's.
* :func:`default_models` — the central default picker's current values.
* :func:`stt_options` — the speech-to-text engines and the local model sizes.
* :func:`key_cards` / :data:`KEY_CARD_SPECS` — the 🔑 Keys cards: one per credentialed
  provider we ship, plus one per endpoint the user added.
* :func:`credit_note` — the honest one-liner for a provider whose quota no API key can read.

A feature that knows which models IT uses (Smart Notes walks its per-field rules) starts from
:func:`central_models` and adds its own rows: core never learns what a feature is.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Optional

from omnia.core.intelligence.providers.hub.usage.old_rows import (
    CLASS_LABELS,
    OldRows,
    UsageKey,
)
from omnia.core.intelligence.providers.hub.usage.sound_source import SoundSource
from omnia.core.language.i18n import Help, Text, tr

if TYPE_CHECKING:
    from omnia.core.components.config import LLMSettings, STTSettings, TTSSettings
    from omnia.core.intelligence.providers.hub.provider_configs import ProviderConfigs

#: No words: a card with nothing to say about its balance.
_NONE = Text("", "")  # i18n: keep (empty)

#: One JSON-shaped row or card handed to the page. ``Any`` because the values are whatever the
#: page renders (names, counts, timestamps, nested field lists), checked by the tests that pin
#: each payload's keys rather than by a type the page could not read anyway.
Row = dict[str, Any]


def llm_default_model(
    llm: LLMSettings, kind: str, suffix: str = "model", provider: str = ""
) -> str:
    """The model id ``provider``'s subsection (empty: the active one) names for ``kind``
    (text/image), or "" when none; ``suffix="mode"``: where an endpoint runs it
    (``text_mode``, ADR-067)."""
    section = llm.subsection(provider or llm.provider)
    if section is None:
        return ""
    field = f"{'text' if kind == 'text' else 'image'}_{suffix}"
    return str(getattr(section, field, "") or "")


def usage_label(kind: str, provider: str) -> str:
    """How the usage table names ``provider`` for ``kind``: as every picker does (ADR-073).

    ``"Gemini (Vertex)"``, or one of the learner's endpoints by its label (``"gpu"``).
    """
    from omnia.core.intelligence.providers.hub.views import provider_labels
    from omnia.core.intelligence.providers.llm.registry import LLM_REGISTRY
    from omnia.core.intelligence.providers.tts.registry import TTS_REGISTRY

    registry = TTS_REGISTRY if kind == "sound" else LLM_REGISTRY
    return provider_labels.ProviderLabels(registry).label(provider)


def llm_row(llm: LLMSettings, kind: str, provider: str = "", model: str = "") -> Row:
    """A text or image row of the usage table: ``provider`` (empty: the active one) and
    ``model`` (empty: that provider's configured one), named as the usage recorder names them.
    """
    provider = llm.canonical_provider(provider or llm.provider)
    return {
        "provider": provider,
        "model": model
        or llm_default_model(llm, kind, provider=provider)
        or "(default)",
        "voice": "",
        "label": usage_label(kind, provider),
    }


def sound_row(
    configs: ProviderConfigs, provider: str = "", model: str = "", voice: str = ""
) -> Row:
    """A sound row of the usage table: ``provider`` (empty: the active one), the model that
    speaks and the voice heard, each the configured one when blank (``""`` when there is none
    to name), as the usage recorder names them."""
    from omnia.core.intelligence.providers.errors import ProviderError

    name = provider or configs.active_tts_name()
    try:
        source = configs.sound_source(name, model=model, voice=voice)
    except ProviderError:
        # A deleted 0.5 engine with no endpoint to speak for it: listed as it was chosen.
        source = SoundSource(name, model)
    return {
        "provider": source.provider,
        "model": source.model,
        "voice": source.spoken(voice),
        "label": usage_label("sound", source.provider),
    }


def central_models(
    llm: LLMSettings, tts: TTSSettings, configs: Optional[ProviderConfigs] = None
) -> dict[str, list[Row]]:
    """The central default (provider, model, voice) per kind, as the usage recorder names them.

    Always listed, so a profile no feature has configured yet still shows a row per kind.

    Args:
        llm: The LLM settings.
        tts: The TTS settings.
        configs: The stored config the two came from. Only it can say which endpoint speaks for
            a deleted 0.5 engine; without it such a choice is listed under its own name.

    Returns:
        ``{"text": [{provider, model, voice, label}], "image": [...], "sound": [...]}``, one
        entry each; an unset text or image model reads ``"(default)"``.
    """
    from omnia.core.intelligence.providers.hub.provider_configs import ProviderConfigs

    return {
        "text": [llm_row(llm, "text")],
        "image": [llm_row(llm, "image")],
        "sound": [sound_row(configs or ProviderConfigs(None, llm, tts))],
    }


#: The counters of a usage row, summed when several stored rows are one row of the table.
_COUNTERS = ("calls", "in_chars", "out_chars", "in_tokens", "out_tokens")


def merge_usage(models: list[Row], usage_rows: list[Row], kind: str) -> list[Row]:
    """Left-join ``models`` (a kind's models-in-use) with the recorded ``usage_rows``.

    Each model gets the counts recorded under its provider, model and voice, 0 / None when
    there are none. A recorded row of ``kind`` that is not in ``models`` is a row too, so ad-hoc
    usage (a one-off playground test) still shows. A row an older build stored counts towards
    the row it belongs to, or is one of its own (:class:`~..usage.old_rows.OldRows`).

    Args:
        models: The kind's models-in-use (``{provider, model, voice}`` entries).
        usage_rows: All recorded usage rows (the recorder snapshot).
        kind: The usage kind to join on ("text" / "image" / "sound").

    Returns:
        ``{provider, label, model, voice, calls, …, last_used_ts}`` rows, the most called
        first and the unused last.
    """
    rows = {
        UsageKey(m["provider"], m["model"], m.get("voice", "")): _unused(
            kind, m["provider"], m["model"], m.get("voice", ""), m.get("label", "")
        )
        for m in models
    }
    recorded = [row for row in usage_rows if row.get("kind") == kind]
    now = [OldRows.own_key(kind, r) for r in recorded if not OldRows.is_old(kind, r)]
    old_rows = OldRows(kind, [*rows, *now])
    for row in recorded:
        key = old_rows.key(row)
        if key not in rows:
            left = (
                CLASS_LABELS.get(key.provider) if old_rows.is_old(kind, row) else None
            )
            rows[key] = _unused(kind, *key, tr(left) if left else "")
        _count(rows[key], row)
    return sorted(rows.values(), key=lambda r: (-r["calls"], -(r["last_used_ts"] or 0)))


def _unused(kind: str, provider: str, model: str, voice: str, label: str) -> Row:
    """A row of the table before any call is counted; ``label`` is how it names the provider
    (:func:`usage_label` when blank)."""
    return {
        "provider": provider,
        "label": label or usage_label(kind, provider),
        "model": model,
        "voice": voice,
        **dict.fromkeys(_COUNTERS, 0),
        "last_used_ts": None,
    }


def _count(row: Row, recorded: Row) -> None:
    """Add a ``recorded`` row's counts to ``row``, keeping the later of their dates."""
    for counter in _COUNTERS:
        row[counter] += int(recorded.get(counter, 0) or 0)
    dates = [ts for ts in (row["last_used_ts"], recorded.get("last_used_ts")) if ts]
    row["last_used_ts"] = max(dates, default=None)


# --- default-model picker --------------------------------------------------------------
def default_models(
    llm: LLMSettings, tts: TTSSettings, stt: STTSettings
) -> dict[str, Row]:
    """Return the central default (provider, model) per kind, for the default picker.

    These central defaults are Omnia's default: what every AI feature reaches unless its own
    pane's Model section names another (ADR-034). ``text``/``image`` read the active LLM provider + its
    text/image model; ``sound`` reads the active TTS provider, its model and its voice
    (Provider → Model → Voice: a blank voice for a provider that has none, e.g.
    google_translate); ``stt`` reads the active speech-to-text provider + its model.

    Returns:
        ``{"text": {provider, model, mode}, "image": {...}, "sound": {...}, "stt": {...}}``
        where ``mode`` is where an endpoint runs the model ("" = not said) and the sound
        entry also has its ``voice`` ("" = the model's own).
    """
    from omnia.core.components.config.models import custom_provider_label

    mode = stt.endpoint_mode if custom_provider_label(stt.provider) else ""
    return {
        **{
            kind: {
                "provider": llm.provider,
                **{key: llm_default_model(llm, kind, key) for key in ("model", "mode")},
            }
            for kind in ("text", "image")
        },
        "sound": _tts_default(tts),
        "stt": {"provider": stt.provider, "model": stt.default_model(), "mode": mode},
    }


def _tts_default(tts: TTSSettings) -> Row:
    """The active TTS provider's model and voice (Provider → Model → Voice): an endpoint's
    ``[tts] endpoint_*``, a cloud provider's ``voice`` and ``model`` (google_translate has
    none); the voice is ``AUTO_VOICES`` while Omnia's default voice is Auto-detect."""
    from omnia.core.components.config.models import custom_provider_label
    from omnia.core.intelligence.providers.presets import AUTO_VOICES

    auto = AUTO_VOICES if tts.auto_detect_voice else ""
    row: Row = {"provider": tts.provider, "model": "", "mode": "", "voice": auto}
    if custom_provider_label(tts.provider):
        row.update(model=tts.endpoint_model, mode=tts.endpoint_mode)
        row["voice"] = auto or tts.endpoint_voice
    elif (active := tts.active()) is not None and hasattr(active, "voice"):
        row["voice"] = auto or str(active.voice or "")
        row["model"] = str(getattr(active, "model", "") or "")
    return row


# --- speech-to-text --------------------------------------------------------------------
def stt_options() -> Row:
    """The speech-to-text picker's choices: every registered cloud provider (ADR-071, D5).

    There is no local engine any more — it moved into omnia-infer, reached like any other
    endpoint — so there is nothing to default to (D2): the tab starts unset.

    Returns:
        ``{"providers": [...], "offered": {engine: [models]}}``.
    """
    from omnia.core.intelligence.providers import stt

    return {
        "providers": list(stt.available_stt_providers()),
        # The models a cloud speech service offers, by its name (``openai``); a server of
        # the user's own (``openai_compatible``) keeps the model configured for it.
        "offered": {
            name: list(models) for name, models in stt.CLOUD_STT_MODELS.items()
        },
    }


# --- key / secret management (Keys subtab) ---------------------------------------------
#: The credentialed LLM providers the Keys subtab manages, in display order. Each spec lists
#: the editable credential fields (key, label, kind) and the honest credit story: only
#: OpenRouter exposes a live balance to an API key (``credit="live"`` → a real quota bar);
#: everyone else keeps quota in their own console (``credit="note"`` → an honest note, never a
#: fabricated bar). ``console`` is a [label, url] pair the page opens via the ``open_url`` op.
#: Every word a card shows is a :class:`~omnia.core.language.i18n.Text`; :func:`key_cards` resolves them.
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


#: What a card's field means, for the ⓘ after its name (``gui/shell/kit/web/info-marker.js``), by field
#: key; a field whose name says it all (an API key) has none.
FIELD_INFO: dict[str, Text] = {
    "project": Help(
        what=Text(
            "The Google Cloud project Vertex AI bills.",
            "Project Google Cloud mà Vertex AI tính phí.",
        ),
        why=Text(
            "Requests are charged to this project.",
            "Các yêu cầu được tính phí vào project này.",
        ),
        watch_out=Text(
            "Left blank, it is read from the service-account JSON.",
            "Để trống thì đọc từ tệp JSON của service account.",
        ),
    ),
    "location": Help(
        what=Text(
            "The region Vertex AI runs your requests in.",
            "Vùng Vertex AI chạy yêu cầu của bạn.",
        ),
        why=Text(
            "Your requests are run, and models offered, in this region.",
            "Yêu cầu của bạn được chạy, và model được cung cấp, ở vùng này.",
        ),
        example=Text("us-central1", "us-central1"),  # i18n: keep (a region id)
        watch_out=Text(
            "Some models are offered in some regions only.",
            "Có model chỉ có ở một số vùng.",
        ),
    ),
    "credentials_path": Help(
        what=Text(
            "The key file of a service account allowed to use Vertex AI, downloaded from "
            "the Google Cloud Console.",
            "Tệp key của một service account được phép dùng Vertex AI, tải từ Google Cloud "
            "Console.",
        ),
        why=Text(
            "It signs your requests, and keeps working without renewal.",
            "Nó ký các yêu cầu của bạn, và dùng được mãi mà không phải gia hạn.",
        ),
        details=Text(
            "It stays on this computer.",
            "Tệp này chỉ nằm trên máy tính này.",
        ),
    ),
    "access_token": Help(
        what=Text(
            "A short-lived token used instead of the JSON file.",
            "Một token ngắn hạn dùng thay cho tệp JSON.",
        ),
        why=Text(
            "Use it when you have no key file at hand.",
            "Dùng khi bạn chưa có sẵn tệp key.",
        ),
        watch_out=Text(
            "It expires within an hour, so the JSON file is the one to keep.",
            "Nó hết hạn trong vòng một giờ, nên tệp JSON mới là thứ nên giữ.",
        ),
    ),
    "base_url": Help(
        what=Text(
            "The address of the server's OpenAI-compatible API.",
            "Địa chỉ API tương thích OpenAI của server.",
        ),
        why=Text(
            "Omnia sends this endpoint's requests there.",
            "Omnia gửi các yêu cầu của endpoint này tới đó.",
        ),
        example=Text(
            "An address usually ending in /v1.",
            "Một địa chỉ thường kết thúc bằng /v1.",
        ),
    ),
    "text_model": Help(
        what=Text(
            "The model a feature writes text with through this endpoint, from the models "
            "the server has.",
            "Model mà một tính năng dùng để viết văn bản qua endpoint này, chọn trong các "
            "model server có.",
        ),
        why=Text(
            "Features that write text use it when they pick this endpoint.",
            "Các tính năng viết văn bản dùng nó khi chọn endpoint này.",
        ),
        details=Text(
            "On an omnia-infer, CPU | GPU beside it, and a model not installed yet is "
            "downloaded when you Save.",
            "Với omnia-infer, có CPU | GPU bên cạnh, và model chưa cài sẽ được tải về khi "
            "bạn bấm Lưu.",
        ),
    ),
    "image_model": Help(
        what=Text(
            "The model a feature makes pictures with through this endpoint.",
            "Model mà một tính năng dùng để tạo ảnh qua endpoint này.",
        ),
        why=Text(
            "Features that make pictures use it when they pick this endpoint.",
            "Các tính năng tạo ảnh dùng nó khi chọn endpoint này.",
        ),
        watch_out=Text(
            "Leave it unset if the server has none.",
            "Để trống nếu server không có.",
        ),
    ),
    "stt_model": Help(
        what=Text(
            "The speech-recognition model used through this endpoint.",
            "Model nhận dạng giọng nói dùng qua endpoint này.",
        ),
        why=Text(
            "Voice Answer and the speech playground turn speech into text with it.",
            "Voice Answer và khu chạy thử giọng nói chuyển giọng nói thành chữ bằng nó.",
        ),
        details=Text(
            "On an omnia-infer, CPU | GPU beside it says where it runs.",
            "Với omnia-infer, CPU | GPU bên cạnh cho biết nó chạy ở đâu.",
        ),
    ),
    "embedding_model": Help(
        what=Text(
            "Turns sentences into vectors.",
            "Biến câu thành vector.",
        ),
        why=Text(
            "Voice Answer's meaning check and the Assistant's search use it.",
            "Kiểm tra ý nghĩa của Voice Answer và tìm kiếm của Assistant dùng nó.",
        ),
    ),
    "ocr_model": Help(
        what=Text(
            "Reads the text in a picture or a PDF page.",
            "Đọc chữ trong một ảnh hoặc một trang PDF.",
        ),
        why=Text(
            "Smart Notes fills a field with the words on a picture. Try it with the button "
            "under this row.",
            "Smart Notes dùng nó để điền chữ trên ảnh vào một field. Hãy thử bằng nút bên "
            "dưới dòng này.",
        ),
        details=Text(
            "On a Mac, macOS's own text recognition does the reading (English and "
            "Vietnamese), and the model downloaded here is its fallback. On Windows and "
            "Linux the model itself reads, English only.",
            "Trên máy Mac, phần nhận dạng chữ có sẵn của macOS sẽ đọc (tiếng Anh và tiếng "
            "Việt), còn model tải ở đây là phương án dự phòng. Trên Windows và Linux, chính "
            "model này đọc, chỉ tiếng Anh.",
        ),
    ),
    "vad_model": Help(
        what=Text(
            "Tells speech from any other sound while you talk.",
            "Phân biệt lời nói với mọi âm thanh khác trong lúc bạn nói.",
        ),
        why=Text(
            "Voice Answer listens with it when How noise is handled is on AI.",
            "Voice Answer nghe bằng nó khi Cách xử lý tiếng ồn đặt ở AI.",
        ),
        details=Text(
            "Silero VAD is 2 MB and runs on the CPU. Use the omnia-infer on this computer: a "
            "server elsewhere adds its delay to every sound.",
            "Silero VAD chỉ 2 MB và chạy trên CPU. Hãy dùng omnia-infer trên máy tính này: "
            "server ở nơi khác sẽ cộng thêm độ trễ vào từng âm thanh.",
        ),
    ),
}


_VECTORS = Text("Sentence embedding model", "Model nhúng câu (sentence embedding)")
_ACTIVITY = Text("Voice-activity model", "Model nhận biết giọng nói")
_PICTURES = Text("Text-in-pictures model", "Model đọc chữ trong ảnh")


def _custom_key_card_specs(llm: LLMSettings) -> list[Row]:
    """One card spec per endpoint the user has added.

    Generated from the settings rather than listed as a constant, which is the whole difference
    between "a provider we ship" and "a provider you configured": there is no fixed set to
    enumerate, so the cards are whatever is in the config right now. That is also what makes a
    newly added endpoint appear in Keys immediately — the list is not a copy of anything.
    """
    specs: list[Row] = []
    from omnia.core.components.config.models import custom_provider_name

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
                # A runtime Omnia runs on this computer has no balance at all, so it says
                # nothing; a server of your own may, somewhere Omnia cannot read.
                "note": (
                    _NONE
                    if _served_here(endpoint)
                    else Text(
                        "Your own endpoint — no balance to read.",
                        "Endpoint của riêng bạn — không có số dư để đọc.",
                    )
                ),
                "fields": [
                    ("base_url", "Base URL", "text", "http://127.0.0.1:8721/v1"),
                    ("api_key", "API key", "secret", ""),
                    # The ids on a server of your own are whatever its operator named them:
                    # "model" is a list the page fills with what the endpoint has (asked when
                    # the card is drawn), the stored id kept on offer when it is not listed.
                    # Never a box to type into (ADR-061).
                    ("text_model", Text("Text model", "Model văn bản"), "model", ""),
                    ("image_model", Text("Image model", "Model ảnh"), "model", ""),
                    (
                        "stt_model",
                        Text("Speech model", "Model giọng nói"),
                        "model",
                        "",
                    ),
                    (
                        "tts_model",
                        Text("Sound model", "Model âm thanh"),
                        "model",
                        "",
                    ),
                    ("embedding_model", _VECTORS, "model", ""),
                    ("ocr_model", _PICTURES, "model", ""),
                    ("vad_model", _ACTIVITY, "model", ""),
                ],
                # Marks it removable: a shipped provider cannot be deleted, one you added can.
                "custom": True,
                # This computer's omnia-infer (an endpoint at its address, ADR-068): the card
                # says so, and where the runtime itself is.
                "local_runtime": _served_here(endpoint),
            }
        )
    return specs


def _served_here(endpoint: object) -> bool:
    """Whether a runtime Omnia manages on this computer serves ``endpoint`` (its address, or an
    older build's ``runtime`` mark): the hub wakes it before each call."""
    from omnia.core.system.native_runtimes.wakers import endpoint_waker

    runtime = str(getattr(endpoint, "runtime", "") or "")
    base_url = str(getattr(endpoint, "base_url", "") or "")
    return endpoint_waker(runtime, base_url) is not None


def card_state(llm: LLMSettings, provider: str) -> Row:
    """A Keys card's chip: ``active`` once Omnia's default is set up, ``unset`` before that.

    A fresh profile's default (Vertex) has no credentials yet. Marking it "active" — and then
    asking it for a balance it cannot give — opened the AI settings on an error before the
    learner had done anything; "not set up" is the truth.
    """
    default = llm.provider == provider
    ready = llm.is_set_up(provider)
    return {"active": default and ready, "unset": default and not ready}


def key_cards(llm: LLMSettings) -> list[Row]:
    """Build the Keys subtab cards: each managed LLM provider's credential fields + state.

    Pure: reads the current values from ``llm`` so the page can show (masked) and edit them.
    ``credit`` is ``"live"`` only for OpenRouter (a real balance is fetchable from its key);
    ``"note"`` flags a provider whose quota lives in its console (with an honest ``note``).
    Its words are in Omnia's current language: the cards go straight to the page.

    Returns:
        One card dict per managed provider:
        ``{id, label, console: [label, url], credit, note, active, unset, fields: [{key, label,
        type, value, placeholder, info}]}`` (``info``: what the field means, for its ⓘ;
        ``""`` when its name says it all) where ``type`` is ``secret`` / ``text`` / ``file`` / ``model`` (text the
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
                "info": tr(FIELD_INFO[key]) if key in FIELD_INFO else "",
                # A model row's mode on an omnia-infer (``text_mode``…, ADR-067); "" elsewhere.
                "mode": str(getattr(sub, key.removesuffix("model") + "mode", "") or ""),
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
                **card_state(llm, spec["id"]),
                "custom": bool(spec.get("custom")),
                "local_runtime": bool(spec.get("local_runtime")),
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


_NOT_SET_UP = Text(
    "Not set up yet: fill in its card under 🔑 Keys to use it.",
    "Chưa thiết lập: hãy điền thẻ của nó trong 🔑 Key để dùng.",
)


def not_set_up_note() -> str:
    """The credit line for a default provider with no credentials yet: neutral, not an error."""
    return tr(_NOT_SET_UP)


def credit_note(provider: str) -> str:
    """An honest one-liner explaining why a provider shows no fetchable credit/quota.

    In Omnia's current language: it goes straight into a page payload.
    """
    return tr(_CREDIT_NOTES.get(provider, _NO_CREDIT_API))
