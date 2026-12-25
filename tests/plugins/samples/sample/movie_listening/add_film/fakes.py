"""Shared stand-ins for the film tests: lines, sound levels, a speech model, a film tool."""

from __future__ import annotations

import wave
from collections.abc import Callable, Sequence
from pathlib import Path

from omnia.core.intelligence.providers.stt.provider import (
    DetailedTranscript,
    STTProvider,
    TimedWord,
    Transcript,
)
from omnia.core.system.native_runtimes.audio_codec.film import SoundLevels
from omnia.plugins.samples.sample.movie_listening.add_film.lines import FilmLine

STEP = 0.02


def line(start: float, end: float, text: str, **more) -> FilmLine:
    return FilmLine(start, end, text, **more)


def levels(
    length: float,
    spoken: Sequence[tuple[float, float]],
    *,
    loud: int = -20,
    quiet: int = -60,
) -> SoundLevels:
    """``length`` seconds of quiet with a voice at each of ``spoken``."""
    steps = []
    for index in range(round(length / STEP)):
        at = index * STEP
        # A voice is not one level: every fifth step dips, as between syllables.
        on = any(start <= at < end for start, end in spoken) and index % 5
        steps.append(loud if on else quiet)
    return SoundLevels(STEP, tuple(steps), tuple(steps))


def write_wav(path: Path, seconds: float) -> Path:
    with wave.open(str(path), "wb") as writer:
        writer.setnchannels(1)
        writer.setsampwidth(2)
        writer.setframerate(16_000)
        writer.writeframes(b"\0\0" * round(seconds * 16_000))
    return path


class ScriptedEar(STTProvider):
    """A speech model that answers from a script, one reply a call."""

    name = "scripted"

    def __init__(self, reply: Callable[[int, str], DetailedTranscript]) -> None:
        self._reply = reply
        self.languages: list[str] = []

    @classmethod
    def from_config(cls, config, http):
        raise NotImplementedError

    @property
    def model(self) -> str:
        return "scripted-1"

    def transcribe(self, audio, *, mime="audio/wav", language=""):
        return Transcript(self.transcribe_detailed(audio, language=language).text)

    def transcribe_detailed(self, audio, *, mime="audio/wav", language=""):
        self.languages.append(language)
        return self._reply(len(self.languages) - 1, language)


def said(
    text: str, *, start: float = 0.0, each: float = 0.4, language: str = "en"
) -> DetailedTranscript:
    """``text`` heard with a time for each word."""
    words = tuple(
        TimedWord(word, start + n * each, start + (n + 1) * each, 0.9)
        for n, word in enumerate(text.split())
    )
    return DetailedTranscript(text, words, language=language)


def untimed(text: str, *, language: str = "en") -> DetailedTranscript:
    return DetailedTranscript.from_transcript(Transcript(text, language=language))
