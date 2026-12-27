"""OpenAI-compatible speech-to-text (``POST {base_url}/audio/transcriptions``, multipart).

One protocol, many servers: OpenAI itself, Groq, and self-hosted faster-whisper / vLLM servers
all accept the same upload. As on the LLM and TTS sides, ``base_url`` ends in ``/v1`` (the
openai family's convention), so the request goes to ``{base_url}/audio/transcriptions``.

Words with their timing come the protocol's own way: ``response_format=verbose_json`` with
``timestamp_granularities[]=word``. A server may add each word's ``probability`` (Omnia's local
one does); OpenAI's does not, and a model that only answers ``json`` refuses the request, which
is then made plainly (words, no timing).

A prompt (:meth:`~..provider.STTProvider.with_prompt`) goes as the protocol's ``prompt`` form field,
which OpenAI, Groq and omnia-infer (faster-whisper's and MLX whisper's ``initial_prompt``) all
read. A server that lists a model's ``capabilities`` (omnia-infer 1.2) is sent a prompt only for
a model that names ``prompt`` among them: Parakeet, Moonshine and a phoneme model get none (asked
once per server and model, :class:`PromptSupport`). A server that lists none (OpenAI, Groq, an
older omnia-infer, whose models are all Whisper) is sent it as before.

Sounds (:meth:`~..provider.STTProvider.transcribe_phonemes`, ADR-101) come from an omnia-infer phoneme
model: ``verbose_json`` with ``reference_text``, read from its ``phonemes``,
``reference_phonemes`` and ``phoneme_inventory``. A reply without them is a server older than 1.2
or a word model, and says so.

Every take is uploaded small (:class:`~..upload.TakeUpload`): mono 16 kHz FLAC with the silence
around the speech cut off, its timings put back in the take's own time. A server that refuses
FLAC while the same take as WAV goes through is sent WAV from then on
(:class:`~..upload.FlacSupport`). Only a refusal of the audio is tried again as WAV: one whose
words name the audio, or one of the plain request (no field of its own to blame). A refusal of
the word timings' fields is not: the plain request that follows it says which it was.

A reply that names another model than the one asked for is refused, never shown: a server that
answers a request for a model it does not have with one it has (omnia-infer before 0.5.1) would
otherwise hand back another model's transcript for the learner's pick.
"""

from __future__ import annotations

import copy
import io
import math
import threading
import time
import urllib.parse
import wave
from collections.abc import Mapping
from typing import Any, ClassVar, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.errors import ProviderError, readable
from omnia.core.intelligence.providers.openai_family import (
    openai_family_base_url,
    require_base_url,
)
from omnia.core.intelligence.providers.stt.phonemes import (
    PhonemeTranscript,
    TimedPhoneme,
    WordPhonemes,
)
from omnia.core.intelligence.providers.stt.provider import (
    WORDS_ONLY,
    DetailedTranscript,
    STTProvider,
    TimedWord,
    Transcript,
    audio_filename,
)
from omnia.core.intelligence.providers.stt.registry import register_stt
from omnia.core.intelligence.providers.stt.upload import (
    REFUSALS,
    FlacSupport,
    PreparedTake,
    TakeUpload,
)
from omnia.core.language.i18n import Text
from omnia.core.system.network.limiter import PROVIDER_LIMITER
from omnia.core.system.network.transport import (
    HttpClient,
    MultipartFile,
    RetryPolicy,
    ThrottledHttpClient,
    UrllibHttpClient,
)

_DEFAULT_MODEL = "whisper-1"
#: OpenAI's own speech-recognition models, offered for the ``openai`` name only: under
#: ``openai_compatible`` the class speaks to a server whose models are its operator's, and its
#: configured model must never be swapped for one of these.
OPENAI_STT_MODELS = ("whisper-1", "gpt-4o-mini-transcribe", "gpt-4o-transcribe")
#: Groq's own speech-recognition models (D5): added because it is one more name on this class.
GROQ_STT_MODELS = ("whisper-large-v3-turbo", "whisper-large-v3")
#: The models each cloud speech service offers, by registry name.
CLOUD_STT_MODELS: dict[str, tuple[str, ...]] = {
    "openai": OPENAI_STT_MODELS,
    "groq": GROQ_STT_MODELS,
}
#: The protocol's request for words with their timing (OpenAI's ``verbose_json``).
_WORD_TIMESTAMPS = {
    "response_format": "verbose_json",
    "timestamp_granularities[]": "word",
}
#: An upload of two minutes of audio on a slow link, plus the server's own transcription time.
UPLOAD_TIMEOUT_SECONDS = 180
_logger = get_logger("providers")
#: The ``temperature`` sent: the model's best guess, once. Left out, a Whisper stuck on a sound
#: with no clear word tries again up to five times, each warmer: 8 to 10 s for words that are
#: made up (measured on short takes; the first guess took 1 to 2.5 s and was right more often).
_ONE_TRY = "0"
#: A take with nothing in it: no bytes, or a WAV header with no frames.
_NO_AUDIO = Text(
    "There is no recorded audio to transcribe.",
    "Không có đoạn ghi âm nào để chuyển thành chữ.",
)
#: A reply from another model than the one asked for (the server swapped it in).
_ANOTHER_MODEL = Text(
    "This server answered with {answered} instead of {model}. Pick a model it has installed, "
    "or install {model} on its card in AI settings → 🔑 Keys.",
    "Server này trả lời bằng {answered} thay vì {model}. Hãy chọn một model nó đã cài, hoặc "
    "cài {model} trên thẻ của nó trong Cài đặt AI → 🔑 Key.",
)


_TOO_OLD = Text(
    "This server answered without sounds: update omnia-infer to 1.2 or later, or pick a sounds "
    "model.",
    "Server này trả lời mà không có âm: hãy cập nhật omnia-infer lên 1.2 trở lên, hoặc chọn một "
    "model nghe âm.",
)


class PromptSupport:
    """Whether a server's model reads a ``prompt``, asked of the server once per base URL and
    model (``GET {base}/models/{id}``) and kept for the session.

    A model whose row lists ``capabilities`` reads a prompt only when ``prompt`` is among them;
    a row with no ``capabilities`` at all (a server that does not say), or a model the server
    cannot be asked about, keeps the protocol's own behaviour: it is sent.
    """

    _known: ClassVar[dict[tuple[str, str], bool]] = {}
    _lock: ClassVar[threading.Lock] = threading.Lock()

    @classmethod
    def reads_prompt(
        cls, http: HttpClient, base_url: str, model: str, headers: dict[str, str]
    ) -> bool:
        key = (base_url, model)
        with cls._lock:
            if key in cls._known:
                return cls._known[key]
        try:
            row = http.get_json(
                f"{base_url}/models/{urllib.parse.quote(model, safe='')}",
                headers=headers,
            )
        except ProviderError:
            return True  # not asked now: asked again next time
        listed = row.get("capabilities") if isinstance(row, dict) else None
        reads = not isinstance(listed, list) or "prompt" in listed
        with cls._lock:
            cls._known[key] = reads
        return reads

    @classmethod
    def forget(cls) -> None:
        """Drop every answer (a test, or a server whose models changed)."""
        with cls._lock:
            cls._known.clear()


def upload_http_client() -> HttpClient:
    """The default transport: a long timeout, and NO retry.

    The shared client retries a POST on a network error, which for a transcription means
    sending (and paying for) the whole recording again after a timeout the server may have
    survived. Still throttled: the remote quota is the same one every provider shares.
    """
    return ThrottledHttpClient(
        UrllibHttpClient(
            timeout=UPLOAD_TIMEOUT_SECONDS, retry=RetryPolicy(max_attempts=1)
        ),
        PROVIDER_LIMITER,
    )


def _hum(seconds: float = 0.5, rate: int = 16_000) -> bytes:
    """A WAV too faint to be a word: enough for a server to load the model that hears it."""
    out = io.BytesIO()
    with wave.open(out, "wb") as writer:
        writer.setnchannels(1)
        writer.setsampwidth(2)
        writer.setframerate(rate)
        writer.writeframes(b"\x08\x00\xf8\xff" * int(seconds * rate / 2))
    return out.getvalue()


@register_stt("openai", "openai_compatible", "groq")
class OpenAICompatibleSTT(STTProvider):
    """Transcribes through any ``/audio/transcriptions`` compatible API."""

    name = "openai_compatible"
    display_names: ClassVar[Mapping[str, str]] = {
        "openai": "OpenAI",  # i18n: keep (a name)
        "openai_compatible": "OpenAI-compatible",  # i18n: keep (a name)
        "groq": "Groq",  # i18n: keep (a name)
    }

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.openai.com/v1",
        model: str = _DEFAULT_MODEL,
        http: Optional[HttpClient] = None,
        mode: str = "",
    ) -> None:
        if not api_key:
            raise ProviderError(
                Text(
                    "OpenAI-compatible speech-to-text requires an api_key (any text for a "
                    "server of your own that does not check one).",
                    "Chuyển giọng nói thành chữ kiểu OpenAI-compatible cần một api_key (gõ "
                    "gì cũng được nếu server của bạn không kiểm tra).",
                )
            )
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._http = http or upload_http_client()
        # Where an omnia-infer endpoint runs the model (``cpu``/``gpu``; "" lets it choose),
        # sent with every request as its ``X-Omnia-Mode`` header.
        self._mode = mode
        # Sent as the ``prompt`` form field when set (:meth:`with_prompt`).
        self._prompt = ""
        # A server of the learner's own, which loads a model when it is asked for.
        self._own_server = False

    @classmethod
    def from_config(
        cls, config: dict[str, Any], http: Optional[HttpClient] = None
    ) -> OpenAICompatibleSTT:
        # Two config names share this class; the name inside the config is what picks the
        # default base URL (openai -> api.openai.com, openai_compatible -> none, must be set).
        built = cls(
            api_key=str(config.get("api_key", "") or ""),
            base_url=openai_family_base_url(config),
            model=str(config.get("model") or _DEFAULT_MODEL),
            http=http,
            mode=str(config.get("mode", "") or ""),
        )
        built._own_server = config.get("provider") not in CLOUD_STT_MODELS
        return built

    @property
    def model(self) -> str:
        return self._model

    def warm(self) -> None:
        """One request with half a second of a very faint hum: the server loads the model."""
        if not self._own_server:
            return
        try:
            self._post(_hum(), "audio/wav", "en", {"response_format": "verbose_json"})
        except ProviderError as exc:
            _logger.info("stt: %s was not loaded early: %s", self._model, exc)

    def with_prompt(self, prompt: str) -> OpenAICompatibleSTT:
        prompted = copy.copy(self)
        prompted._prompt = prompt.strip()
        return prompted

    def transcribe(
        self, audio: bytes, *, mime: str = "audio/wav", language: str = ""
    ) -> Transcript:
        return self._parse(self._post(audio, mime, language), language)

    def transcribe_detailed(
        self, audio: bytes, *, mime: str = "audio/wav", language: str = ""
    ) -> DetailedTranscript:
        try:
            response = self._post(audio, mime, language, _WORD_TIMESTAMPS)
        except ProviderError as exc:
            # 400 from most servers, 422 from a FastAPI one that rejects the form's fields.
            if exc.status_code not in (400, 422):
                raise
            # A refusal of the format, not of the audio: the plain reply still has the words.
            return super().transcribe_detailed(audio, mime=mime, language=language)
        return self._detailed(response, self._parse(response, language), self._model)

    def _post(
        self,
        audio: bytes,
        mime: str,
        language: str,
        fields: Optional[dict[str, str]] = None,
    ) -> dict[str, Any]:
        """Upload ``audio`` and return the server's JSON reply.

        Args:
            fields: Form fields added to the standard ones, for one request (a subclass asking
                its own server for more than the protocol's ``json`` reply).
        """
        if TakeUpload.empty(audio, mime):
            raise ProviderError(_NO_AUDIO)
        form = {
            "model": self._model,
            "response_format": "json",
            "temperature": _ONE_TRY,
        }
        if language:
            form["language"] = language
        if self._prompt and self._reads_prompt():
            form["prompt"] = self._prompt
        form.update(self._extra_fields())
        form.update(fields or {})
        base = require_base_url(self._base_url)
        # Made small before it is sent: mono 16 kHz FLAC, the silence around the speech cut;
        # WAV again only for a refusal of the FLAC itself.
        try:
            upload, response = TakeUpload.shared().send(
                audio,
                mime,
                lambda take: self._send(base, form, take),
                server=(base, self._model),
                error=ProviderError,
                refuses_flac=lambda exc: _refuses_flac(exc, bool(fields)),
            )
        except ProviderError as exc:
            raise readable(exc) from exc
        answered = response.get("model")
        if isinstance(answered, str) and answered and answered != self._model:
            # Never another model's words under the learner's pick (no silent fallback).
            raise ProviderError(
                _ANOTHER_MODEL.format(model=self._model, answered=answered)
            )
        return upload.restore(response)

    def _send(
        self, base: str, form: dict[str, str], upload: PreparedTake
    ) -> dict[str, Any]:
        """POST one prepared take with ``form``; the server's JSON reply."""
        started = time.monotonic()
        response = self._http.post_multipart(
            f"{base}/audio/transcriptions",
            form,
            {
                "file": MultipartFile(
                    audio_filename(upload.mime), upload.data, upload.mime
                )
            },
            headers=self._headers(),
        )
        _logger.info(
            "stt: %s heard %s in %.1f s",
            self._model,
            upload.summary(),
            time.monotonic() - started,
        )
        return response

    def transcribe_phonemes(
        self,
        audio: bytes,
        *,
        mime: str = "audio/wav",
        language: str = "",
        reference: str = "",
    ) -> PhonemeTranscript:
        fields = {"response_format": "verbose_json"}
        if reference.strip():
            fields["reference_text"] = " ".join(reference.split())[:1000]
        # A phoneme model never takes a prompt (it must hear what was said, not what was
        # meant): this provider's prompt, if any, is left out.
        response = self.with_prompt("")._post(audio, mime, language, fields)
        return self._phoneme_transcript(response, self._model)

    def _reads_prompt(self) -> bool:
        """Whether this provider's model reads a prompt (:class:`PromptSupport`)."""
        return PromptSupport.reads_prompt(
            self._http, require_base_url(self._base_url), self._model, self._headers()
        )

    def _headers(self) -> dict[str, str]:
        from omnia.core.intelligence.providers.endpoints.mode_header import ModeHeader

        return {"Authorization": f"Bearer {self._api_key}", **ModeHeader.of(self._mode)}

    def _extra_fields(self) -> dict[str, str]:
        """Form fields a subclass adds to the standard request (none for a remote API)."""
        return {}

    @staticmethod
    def _parse(response: dict[str, Any], language: str) -> Transcript:
        """Read the ``json`` response; ``confidence`` is honoured when a server adds one."""
        text = response.get("text")
        if not isinstance(text, str):
            raise ProviderError(
                Text(
                    "The speech-to-text server answered without a transcript.",
                    "Server chuyển giọng nói thành chữ trả lời mà không kèm bản chữ.",
                )
            )
        confidence = response.get("confidence")
        return Transcript(
            text=text,
            confidence=(
                float(confidence) if isinstance(confidence, (int, float)) else None
            ),
            language=str(response.get("language") or language or ""),
        )

    @staticmethod
    def _phoneme_transcript(response: dict[str, Any], model: str) -> PhonemeTranscript:
        """Read a phoneme model's ``verbose_json`` reply.

        Raises:
            ProviderError: A reply with no phonemes (a word model, or omnia-infer before 1.2).
        """
        inventory = response.get("phoneme_inventory")
        if not isinstance(inventory, str):
            raise ProviderError(
                WORDS_ONLY
                if isinstance(response.get("text"), str) and "words" in response
                else _TOO_OLD
            )
        rows = response.get("phonemes")
        if isinstance(rows, list):
            heard = tuple(
                TimedPhoneme(
                    str(row["phoneme"]),
                    _seconds(row.get("start")),
                    _seconds(row.get("end")),
                    _probability(row.get("probability")),
                )
                for row in rows
                if isinstance(row, dict) and str(row.get("phoneme") or "").strip()
            )
        else:
            heard = tuple(
                TimedPhoneme(symbol)
                for symbol in str(response.get("text") or "").split()
            )
        reference = tuple(
            WordPhonemes(
                str(row.get("word") or ""),
                tuple(str(p) for p in row.get("phonemes") or () if str(p).strip()),
            )
            for row in response.get("reference_phonemes") or ()
            if isinstance(row, dict)
        )
        return PhonemeTranscript(
            phonemes=heard,
            reference=reference,
            inventory=inventory,
            reference_inventory=str(response.get("reference_inventory") or inventory),
            model=str(response.get("model") or model),
            duration=_seconds(response.get("duration")),
        )

    @staticmethod
    def _detailed(
        response: dict[str, Any], transcript: Transcript, model: str
    ) -> DetailedTranscript:
        """Read a ``verbose_json`` reply's ``words``; without them, the text is split.

        The confidence is the server's own when it sends one, else the segments' mean
        probability (``exp(avg_logprob)``, as Whisper reports them).
        """
        rows = response.get("words")
        if not isinstance(rows, list):
            return DetailedTranscript.from_transcript(transcript, model)
        listed = [
            row
            for row in rows
            if isinstance(row, dict) and str(row.get("word") or "").strip()
        ]
        words = tuple(
            TimedWord(
                "".join(str(row["word"]) for row in group).strip(),
                _seconds(group[0].get("start")),
                _seconds(group[-1].get("end")),
                _least(_probability(row.get("probability")) for row in group),
            )
            for group in _whole_words(listed)
        )
        confidence = transcript.confidence
        if confidence is None:
            confidence = _segments_confidence(response.get("segments"))
        return DetailedTranscript(
            text=transcript.text,
            words=words,
            confidence=confidence,
            language=transcript.language,
            model=str(response.get("model") or model),
            duration=_seconds(response.get("duration")),
        )


def _refuses_flac(exc: ProviderError, fields: bool) -> bool:
    """Whether ``exc`` is a server refusing a FLAC take itself, so it may read the same take as
    WAV: a refusal whose words name the audio (:meth:`FlacSupport.about_audio`), or any refusal
    of a request with no ``fields`` of its own (the plain one, asked after the one with the word
    timings' fields was refused: those fields cannot be what it refuses).
    """
    if exc.status_code not in REFUSALS:
        return False
    said = exc.body.decode("utf-8", "replace") if exc.body else ""
    return not fields or FlacSupport.about_audio(exc.status_code, said)


def _whole_words(rows: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    """The listed pieces grouped into the words they spell.

    Whisper's word timestamps are tokens that start with a space when they start a word:
    "end-to-end" arrives as ``" end"``, ``"-to"``, ``"-end"``, which read "end -to -end" once
    each piece was shown as a word. A piece with no space before it continues the word before
    it. A server that marks no word with a space (OpenAI's own) lists whole words: each is
    one, as before.
    """
    spaced = any(str(row["word"])[:1].isspace() for row in rows[1:])
    groups: list[list[dict[str, Any]]] = []
    for row in rows:
        joins = spaced and groups and not str(row["word"])[:1].isspace()
        if joins:
            groups[-1].append(row)
        else:
            groups.append([row])
    return groups


def _least(values: Any) -> Optional[float]:
    """The lowest of ``values`` that are known: a word is as sure as its least sure piece."""
    known = [value for value in values if value is not None]
    return min(known) if known else None


def _number(value: Any) -> Optional[float]:
    """A JSON number as a float; None for anything else (a boolean included)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def _seconds(value: Any) -> Optional[float]:
    """A time in seconds from the reply, or None when it is not a number or is negative."""
    number = _number(value)
    return number if number is not None and number >= 0 else None


def _probability(value: Any) -> Optional[float]:
    """A probability from the reply, held to 0-1, or None when it is not a number."""
    number = _number(value)
    return None if number is None else min(1.0, max(0.0, number))


def _segments_confidence(segments: Any) -> Optional[float]:
    """The segments' mean ``exp(avg_logprob)``, or None when they carry none."""
    if not isinstance(segments, list):
        return None
    logprobs = [
        number
        for segment in segments
        if isinstance(segment, dict)
        and (number := _number(segment.get("avg_logprob"))) is not None
    ]
    if not logprobs:
        return None
    probabilities = [min(1.0, max(0.0, math.exp(value))) for value in logprobs]
    return round(sum(probabilities) / len(probabilities), 3)
