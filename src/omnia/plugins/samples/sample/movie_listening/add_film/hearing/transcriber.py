"""A film's lines from a speech model (:class:`FilmTranscriber`). Pure.

The provider is asked for the words with their times (:meth:`STTProvider.transcribe_detailed`).
Which models give them is the model's affair: every Whisper, Parakeet and Moonshine does, a chat
model that also hears does not. The first piece tells: with no times, the sound is cut again into
pieces as short as a line, and each piece's own start and end are its line's; the card then marks
the word being said by estimate.
"""

from __future__ import annotations

import io
import wave
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from omnia.core.intelligence.providers.stt.provider import (
    DetailedTranscript,
    STTProvider,
)
from omnia.plugins.samples.sample.movie_listening.add_film.hearing.line_builder import (
    LineBuilder,
    SpokenWord,
)
from omnia.plugins.samples.sample.movie_listening.add_film.hearing.pieces import (
    Piece,
    PieceCutter,
)
from omnia.plugins.samples.sample.movie_listening.add_film.hearing.speech_map import (
    SpeechMap,
)
from omnia.plugins.samples.sample.movie_listening.add_film.lines import FilmLine

#: Told how many pieces are done, of how many.
Progress = Callable[[int, int], None]


class WavFile:
    """A 16-bit WAV on disk, read a stretch at a time (a film's sound is 200 MB)."""

    def __init__(self, path: Path) -> None:
        self.path = path

    def between(self, start: float, end: float) -> bytes:
        """``start`` to ``end`` seconds, as a WAV file of their own."""
        with wave.open(str(self.path), "rb") as source:
            rate = source.getframerate()
            first = min(source.getnframes(), max(0, int(start * rate)))
            source.setpos(first)
            data = source.readframes(max(0, int(end * rate) - first))
            out = io.BytesIO()
            with wave.open(out, "wb") as writer:
                writer.setnchannels(source.getnchannels())
                writer.setsampwidth(source.getsampwidth())
                writer.setframerate(rate)
                writer.writeframes(data)
            return out.getvalue()


@dataclass(frozen=True)
class HeardFilm:
    """What the model heard.

    Attributes:
        lines: Its lines, in seconds of the sound.
        timed: Whether the model gave its words' times.
        languages: The languages it said it heard, the most frequent first.
    """

    lines: tuple[FilmLine, ...]
    timed: bool = True
    languages: tuple[str, ...] = ()


class FilmTranscriber:
    """Hears a sound through a speech provider.

    Args:
        provider: The speech model.
        language: What is spoken (``""``: the model says).
        check: Called between two pieces; raises to stop (the learner cancelled).
    """

    def __init__(
        self,
        provider: STTProvider,
        *,
        language: str = "en",
        check: Callable[[], None] = lambda: None,
    ) -> None:
        self._provider = provider
        self._language = language
        self._check = check

    def hear(
        self,
        sound: WavFile,
        speech: SpeechMap,
        on_piece: Progress = lambda _done, _all: None,
    ) -> HeardFilm:
        """The lines of ``sound``.

        Raises:
            ProviderError: The model failed.
        """
        pieces = PieceCutter().cut(speech)
        words: list[SpokenWord] = []
        said: list[str] = []
        for number, piece in enumerate(pieces, 1):
            transcript = self.transcribe(sound, piece)
            if transcript.text.strip() and not self.has_times(transcript):
                return self._by_piece(sound, speech, on_piece)
            words += self.words_of(transcript, piece)
            said.append(transcript.language)
            on_piece(number, len(pieces))
        lines = LineBuilder().lines(sorted(words, key=lambda word: word.start))
        return HeardFilm(tuple(lines), True, self._languages(said))

    def _by_piece(
        self, sound: WavFile, speech: SpeechMap, on_piece: Progress
    ) -> HeardFilm:
        """No word times: one line a piece."""
        pieces = PieceCutter.by_line().cut(speech)
        lines, said = [], []
        for number, piece in enumerate(pieces, 1):
            transcript = self.transcribe(sound, piece)
            text = " ".join(transcript.text.split())
            if text:
                lines.append(FilmLine(piece.start, piece.end, text))
            said.append(transcript.language)
            on_piece(number, len(pieces))
        return HeardFilm(tuple(lines), False, self._languages(said))

    def transcribe(self, sound: WavFile, piece: Piece) -> DetailedTranscript:
        """One stretch of ``sound``, heard."""
        self._check()
        return self._provider.transcribe_detailed(
            sound.between(piece.start, piece.end),
            mime="audio/wav",
            language=self._language,
        )

    @staticmethod
    def has_times(transcript: DetailedTranscript) -> bool:
        """Whether every word of it has its time."""
        return bool(transcript.words) and all(
            word.start is not None and word.end is not None for word in transcript.words
        )

    @staticmethod
    def words_of(transcript: DetailedTranscript, piece: Piece) -> list[SpokenWord]:
        """Its timed words, in seconds of the whole sound."""
        return [
            SpokenWord(
                word.text.strip(),
                piece.start + word.start,
                piece.start + word.end,
                word.probability,
            )
            for word in transcript.words
            if word.start is not None and word.end is not None and word.text.strip()
        ]

    @staticmethod
    def _languages(said: list[str]) -> tuple[str, ...]:
        named = [language.lower() for language in said if language]
        return tuple(sorted(set(named), key=lambda one: -named.count(one)))
