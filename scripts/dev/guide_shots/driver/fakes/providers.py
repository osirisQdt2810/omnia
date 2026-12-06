"""Canned AI providers: speech-to-text, text and speech that answer from a script, offline.

Real provider subclasses behind the real interfaces, so every feature that asks the provider
hub gets an answer without a network, a key or a model download. What they answer is the
:class:`CannedScript` the running shot set: the transcript a ``speak`` step names, with each
word's probability for the Pronunciation check. They are registered under one name,
:data:`CANNED`, only while a reviewer shot runs (:class:`~.services.CannedServices`): the
settings pages list every registered provider, and a pane shot must show the real ones.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, ClassVar, Optional

from omnia.core.providers.base import BUILTIN
from omnia.core.providers.llm.base import LLMProvider
from omnia.core.providers.stt.base import (
    DetailedTranscript,
    STTProvider,
    TimedWord,
    Transcript,
)
from omnia.core.providers.tts.base import TTSProvider
from scripts.dev.guide_shots.driver.fakes.audio import silent_wav

#: The registry name every canned provider answers to.
CANNED = "guide_shots"
#: How long each canned word lasts, for the timings a word-by-word view shows.
_WORD_SECONDS = 0.4


@dataclass
class CannedScript:
    """What the canned providers answer for the shot being taken.

    Attributes:
        transcript: What the speech-to-text stand-in "hears".
        words: ``(word, probability)`` for each word heard; empty: every word at 0.95.
        reply: What the text stand-in writes.
    """

    transcript: str = ""
    words: Sequence[tuple[str, float]] = ()
    reply: str = "A short, canned reply for the guide's picture."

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


class CannedSTT(STTProvider):
    """Speech-to-text that hears the script's transcript, named as the default engine's model."""

    name = "CannedSTT"
    locality = BUILTIN
    #: The script every instance reads; set by the shot being taken.
    script: ClassVar[CannedScript] = CannedScript()
    #: The model shown wherever a view names the engine: the default local model's.
    MODEL = "small"

    @classmethod
    def from_config(cls, config: dict[str, Any], http: Any = None) -> CannedSTT:
        """Built like any provider; nothing in ``config`` matters."""
        del config, http
        return cls()

    @property
    def model(self) -> str:
        """The model name a view shows."""
        return self.MODEL

    def transcribe(
        self, audio: bytes, *, mime: str = "audio/wav", language: str = ""
    ) -> Transcript:
        """The script's transcript, whatever ``audio`` holds."""
        del audio, mime
        return Transcript(self.script.transcript, 0.93, language or "en")

    def transcribe_detailed(
        self, audio: bytes, *, mime: str = "audio/wav", language: str = ""
    ) -> DetailedTranscript:
        """The script's transcript, word by word, with the script's probabilities."""
        del audio, mime
        words = self.script.timed_words()
        return DetailedTranscript(
            text=self.script.transcript,
            words=words,
            confidence=0.93,
            language=language or "en",
            model=self.MODEL,
            duration=len(words) * _WORD_SECONDS,
        )


class CannedLLM(LLMProvider):
    """A text model that writes the script's reply."""

    name = "CannedLLM"
    script: ClassVar[CannedScript] = CannedScript()

    @classmethod
    def from_config(cls, config: dict[str, Any], http: Any = None) -> CannedLLM:
        """Built like any provider; nothing in ``config`` matters."""
        del config, http
        return cls()

    def generate_text(
        self,
        prompt: str,
        *,
        system: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> str:
        """The script's reply, whatever was asked."""
        del prompt, system, temperature, max_tokens
        return self.script.reply


class CannedTTS(TTSProvider):
    """A voice that says nothing: a short silent WAV for any text."""

    name = "CannedTTS"
    audio_ext = "wav"

    @classmethod
    def from_config(cls, config: dict[str, Any], http: Any = None) -> CannedTTS:
        """Built like any provider; nothing in ``config`` matters."""
        del config, http
        return cls()

    def synthesize(
        self,
        text: str,
        *,
        lang: Optional[str] = None,
        voice: Optional[str] = None,
        speed: float = 1.0,
    ) -> bytes:
        """Half a second of silence, whatever ``text`` says."""
        del text, lang, voice, speed
        return silent_wav(0.5)
