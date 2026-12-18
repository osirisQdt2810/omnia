"""Canned AI providers: speech-to-text, text and speech that answer from a script, offline.

Real provider subclasses behind the real interfaces, so every feature that asks the provider
hub gets an answer without a network, a key or a model download. What they answer is the
:class:`CannedScript` of the running shot: what a ``speak`` step says was heard (in the take, by
a stronger model, in the synthetic voice), and what an ``llm_reply`` or ``ask`` step says the text
model writes.

The Scoring model (Voice Answer's Fit to the answer and Acoustic check) is :class:`CannedScorer`,
put in place of omnia-infer's scorer for every shot: what a step's ``fit`` says each candidate
fits.

The answering lives in three mixins (:class:`CannedSpeechToText`, :class:`CannedText`,
:class:`CannedVoice`), so the same behaviour serves twice:

* :class:`CannedSTT`, :class:`CannedLLM` and :class:`CannedTTS`, registered under one name,
  :data:`CANNED`, while a shot outside the settings window runs;
* a **shadow** of every registered provider class (:meth:`CannedScript.shadow_of`): the mixin
  first, the real class second, so the shadow keeps everything the settings pages read from the
  class (its name, display name, voices, models) and only its input and output are canned. A
  feature that pins a provider by name (a re-check model, an Auto-detect voice, the Assistant's
  choice) then gets an answer from the script too.
"""

from __future__ import annotations

import io
import math
import threading
import time
import wave
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any, ClassVar, Optional

from omnia.core.intelligence.providers.llm.context_window import ContextWindow
from omnia.core.intelligence.providers.llm.provider import (
    LLMProvider,
    PromptParts,
    StreamChunk,
)
from omnia.core.intelligence.providers.stt.provider import (
    DetailedTranscript,
    STTProvider,
    TimedWord,
    Transcript,
)
from omnia.core.intelligence.providers.tts.provider import TTSProvider
from scripts.dev.guide_shots.image import PngEncoder

#: The registry name the canned providers answer to.
CANNED = "guide_shots"
#: How long each canned word lasts, for the timings a word-by-word view shows.
_WORD_SECONDS = 0.4
#: The canned voice speaks at this rate, the microphone records at 16 kHz: a clip is told from a
#: take by its header alone.
VOICE_RATE = 22050
#: The model the canned speech-to-text answers as when none is asked for (the default local
#: engine's), and so the one that heard the take.
TAKE_MODEL = "small"
#: How long a stream waits, at most, once it reached ``pause_after`` (a shot ends long before).
_PAUSE_LIMIT_S = 120.0
#: Longer than the Assistant's batching interval (80 ms), so what streamed so far is posted.
_BATCH_GAP_S = 0.15
#: How well the take fits a candidate the shot's ``fit`` does not name.
_UNFIT = 0.05


@dataclass(frozen=True)
class CannedSpeech:
    """What a model "hears": a transcript, and how sure it is of each word.

    Attributes:
        transcript: The text heard.
        words: ``(word, probability)`` per word; empty: every word of ``transcript`` at 0.95.
    """

    transcript: str = ""
    words: Sequence[tuple[str, float]] = ()

    @classmethod
    def of(cls, data: Any) -> CannedSpeech:
        """The speech a step's ``{transcript, words}`` (or bare transcript) describes."""
        if isinstance(data, str):
            return cls(data)
        return cls(
            str(data.get("transcript", "")),
            tuple((str(word), float(p)) for word, p in data.get("words", [])),
        )

    def timed_words(self) -> tuple[TimedWord, ...]:
        """The heard words with even timings and their probabilities."""
        pairs = list(self.words) or [(word, 0.95) for word in self.transcript.split()]
        return tuple(
            TimedWord(
                word,
                start=i * _WORD_SECONDS,
                end=(i + 1) * _WORD_SECONDS,
                probability=probability,
            )
            for i, (word, probability) in enumerate(pairs)
        )


@dataclass
class CannedScript:
    """What the canned providers answer for the shot being taken (one per shot).

    Attributes:
        take: What the model that grades a take hears in it.
        recheck: What any other model hears in the take (a re-check); None: ``take``.
        voice: What a model hears in the synthetic voice ("is it me or the model?"); None:
            ``take``.
        reply: What the text model writes for a prompt no ``replies`` entry matches.
        replies: ``(match, text)``: the text written for a prompt containing ``match``.
        pause_after: A stream stops after this many characters until the shot ends (0: never).
        fit: How well the take fits a candidate transcript containing a key (case aside), as a
            share of what was heard (``{"pounce": 0.63}``); any other candidate fits
            :data:`_UNFIT` as well.
    """

    take: CannedSpeech = field(default_factory=CannedSpeech)
    recheck: Optional[CannedSpeech] = None
    voice: Optional[CannedSpeech] = None
    reply: str = "A short, canned reply for the guide's picture."
    replies: list[tuple[str, str]] = field(default_factory=list)
    pause_after: int = 0
    fit: dict[str, float] = field(default_factory=dict)
    #: Set when the shot ends: a stream held at ``pause_after`` lets go.
    released: threading.Event = field(default_factory=threading.Event)

    def heard(self, audio: bytes, model: str) -> CannedSpeech:
        """What ``model`` hears in ``audio``: the voice's clip, the take, or a re-check of it."""
        if is_voice_clip(audio):
            return self.voice or self.take
        if model and model != TAKE_MODEL:
            return self.recheck or self.take
        return self.take

    def scores(self, candidates: Sequence[str]) -> list[float]:
        """Each candidate's log-probability on the take: what was heard (the first) at 0, a
        candidate containing a key of :attr:`fit` at the log of its share."""
        heard = candidates[0].lower() if candidates else ""
        scores = []
        for index, text in enumerate(candidates):
            shares = [
                share
                for key, share in self.fit.items()
                if key.lower() in text.lower() and key.lower() not in heard
            ]
            scores.append(
                0.0 if index == 0 else math.log(shares[0] if shares else _UNFIT)
            )
        return scores

    def reply_to(self, prompt: str) -> str:
        """The text written for ``prompt``: the first matching reply, else the default."""
        for match, text in self.replies:
            if match in prompt:
                return text
        return self.reply

    @staticmethod
    def shadow_of(real: type[Any], kind: str) -> type[Any]:
        """``real``'s shadow: answers from the script, reads like ``real`` everywhere else.

        Args:
            real: A registered provider class.
            kind: ``"llm"``, ``"tts"`` or ``"stt"``.
        """
        mixin = {"llm": CannedText, "tts": CannedVoice, "stt": CannedSpeechToText}[kind]
        return type(real.__name__, (mixin, real), {"__module__": real.__module__})


def is_voice_clip(audio: bytes) -> bool:
    """Whether ``audio`` is a clip of the canned voice (a WAV at :data:`VOICE_RATE`)."""
    try:
        with wave.open(io.BytesIO(audio), "rb") as clip:
            return clip.getframerate() == VOICE_RATE
    except (wave.Error, EOFError):
        return False


def _voice_wav(seconds: float = 0.5) -> bytes:
    """``seconds`` of silence at :data:`VOICE_RATE`, the canned voice's clip."""
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(VOICE_RATE)
        out.writeframes(b"\x00\x00" * int(VOICE_RATE * seconds))
    return buffer.getvalue()


class CannedProvider:
    """What every canned provider shares: the script, and a construction with no I/O."""

    #: The script every canned provider and shadow reads; :meth:`play` sets it per shot.
    script: ClassVar[CannedScript] = CannedScript()

    @classmethod
    def play(cls, script: CannedScript) -> None:
        """Every canned provider and shadow answers from ``script`` from now on."""
        CannedProvider.script = script

    @classmethod
    def from_config(cls, config: dict[str, Any], http: Any = None) -> Any:
        """Built like any provider, without the real class's ``__init__`` (no key, no client).

        Only ``config["model"]`` is kept: it is the model a view names.
        """
        del http
        provider = cls.__new__(cls)
        provider._canned_model = str(config.get("model", "") or "")
        return provider


class CannedSpeechToText(CannedProvider):
    """Hears the script, as the model it was built for (``small`` when none was named)."""

    _canned_model: str = ""

    @property
    def model(self) -> str:
        """The model a view shows."""
        return self._canned_model or TAKE_MODEL

    def pending_download(self) -> str:
        """Nothing to download: the canned model is always there."""
        return ""

    def transcribe(
        self, audio: bytes, *, mime: str = "audio/wav", language: str = ""
    ) -> Transcript:
        """What this model hears in ``audio``."""
        del mime
        heard = self.script.heard(audio, self.model)
        return Transcript(heard.transcript, 0.93, language or "en")

    def transcribe_detailed(
        self, audio: bytes, *, mime: str = "audio/wav", language: str = ""
    ) -> DetailedTranscript:
        """What this model hears in ``audio``, word by word, with the script's probabilities."""
        del mime
        heard = self.script.heard(audio, self.model)
        words = heard.timed_words()
        return DetailedTranscript(
            text=heard.transcript,
            words=words,
            confidence=0.93,
            language=language or "en",
            model=self.model,
            duration=len(words) * _WORD_SECONDS,
        )


class CannedText(CannedProvider):
    """A text model that writes the script's replies, streaming them word by word.

    It calls no tools (ADR-070): a canned reply cites the sources the one-call answer is shown,
    so the Assistant must answer the one-call way, whatever provider class it stands in for.
    """

    supports_tools = False

    def context_window(self, model: str = "") -> ContextWindow:
        """Unknown: the shadowed class would ask its server, and a shot never reaches one."""
        del model
        return ContextWindow()

    def generate_text(
        self,
        prompt: str,
        *,
        system: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> str:
        """The script's reply to ``prompt``."""
        del temperature, max_tokens
        return self.script.reply_to(f"{system or ''}\n{prompt}")

    def generate_text_with_usage(
        self, prompt: str, **kwargs: Any
    ) -> tuple[str, Optional[dict[str, int]]]:
        """The reply, and no usage."""
        return self.generate_text(prompt, system=kwargs.get("system")), None

    def generate_cached_text(
        self, parts: PromptParts, **kwargs: Any
    ) -> tuple[str, Optional[dict[str, int]]]:
        """The reply to the whole prompt, and no usage."""
        return self.generate_text(parts.joined(), system=kwargs.get("system")), None

    def generate_json(
        self, prompt: str, **kwargs: Any
    ) -> tuple[str, Optional[dict[str, int]]]:
        """The reply (a list's ``llm_reply`` writes the JSON a feature asks for), no usage."""
        return self.generate_text(prompt, system=kwargs.get("system")), None

    def stream_text(self, parts: PromptParts, **kwargs: Any) -> Any:
        """The reply, a word at a time; held after ``pause_after`` characters until released.

        The piece that crosses ``pause_after`` comes a moment after the one before it: the
        Assistant posts what streamed in batches, by time, and a batch is posted when a piece
        arrives late enough. Then the stream waits for the shot to end.
        """
        text = self.generate_text(parts.joined(), system=kwargs.get("system"))
        script = self.script
        pause, written = script.pause_after, 0
        for piece in _pieces(text):
            crossing = pause and written < pause <= written + len(piece)
            if crossing:
                time.sleep(_BATCH_GAP_S)
            written += len(piece)
            yield StreamChunk(text=piece)
            if crossing:
                script.released.wait(_PAUSE_LIMIT_S)

    def generate_image(self, prompt: str, *, size: str = "1024x1024") -> bytes:
        """A small, plain picture (a soft blue square), whatever was asked."""
        del prompt, size
        return _plain_png()

    def generate_image_with_usage(
        self, prompt: str, *, size: str = "1024x1024"
    ) -> tuple[bytes, Optional[dict[str, int]]]:
        """The picture, and no usage."""
        return self.generate_image(prompt, size=size), None


class CannedVoice(CannedProvider):
    """A voice that says nothing: a short silent clip, at :data:`VOICE_RATE`, for any text."""

    audio_ext = "wav"

    def synthesize(
        self,
        text: str,
        *,
        lang: Optional[str] = None,
        voice: Optional[str] = None,
        speed: float = 1.0,
    ) -> bytes:
        """Half a second of the canned voice's silence, whatever ``text`` says."""
        del text, lang, voice, speed
        return _voice_wav()


class CannedScorer(CannedProvider):
    """The Scoring model: omnia-infer's ``InferScorer``, answering from the script."""

    def __init__(self, config: Any, factory: Any = None, http: Any = None) -> None:
        del factory, http
        self._config = dict(config)

    @property
    def model(self) -> str:
        """The Scoring model's id."""
        return str(self._config.get("model", "") or "")

    def score(
        self,
        audio: bytes,
        candidates: Sequence[str],
        *,
        language: str = "",
        mime: str = "audio/wav",
    ) -> list[float]:
        """What the shot's ``fit`` says of each candidate."""
        del audio, language, mime
        return self.script.scores(list(candidates))


class CannedSTT(CannedSpeechToText, STTProvider):
    """The canned speech-to-text, registered as :data:`CANNED`."""

    name = "CannedSTT"


class CannedLLM(CannedText, LLMProvider):
    """The canned text model, registered as :data:`CANNED`."""

    name = "CannedLLM"


class CannedTTS(CannedVoice, TTSProvider):
    """The canned voice, registered as :data:`CANNED`."""

    name = "CannedTTS"


def _pieces(text: str) -> list[str]:
    """``text`` split after each space, so the pieces join back to it exactly."""
    pieces, start = [], 0
    for i, char in enumerate(text):
        if char == " ":
            pieces.append(text[start : i + 1])
            start = i + 1
    if start < len(text):
        pieces.append(text[start:])
    return pieces


def _plain_png(side: int = 64) -> bytes:
    """A ``side``-pixel square of one soft blue, as an opaque PNG."""
    row = bytes((120, 160, 220)) * side
    return PngEncoder().encode(side, side, row * side, len(row))
