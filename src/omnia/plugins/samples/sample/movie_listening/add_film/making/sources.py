"""The subtitles a film already has (:class:`SourceFinder`), and their lines
(:class:`SourceReader`). Pure.

A subtitle is a help and never a need: when none is found, or the learner says so, a speech model
writes the lines.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.system.native_runtimes.audio_codec.film import FilmInfo, FilmTool
from omnia.plugins.samples.sample.movie_listening.add_film.lines import (
    LineCleaner,
    SubtitleText,
)
from omnia.plugins.samples.sample.movie_listening.add_film.making.request import (
    FILE,
    TRACK,
    LineSource,
)
from omnia.plugins.samples.sample.movie_listening.scene.fields import FilmLine

ENGLISH, VIETNAMESE, OTHER = "en", "vi", ""
_CODES = {
    "en": ENGLISH,
    "eng": ENGLISH,
    "english": ENGLISH,
    "vi": VIETNAMESE,
    "vie": VIETNAMESE,
    "vietnamese": VIETNAMESE,
}
_BRACKETS = re.compile(r"\[[^\]]*\]|\([^)]*\)|\{[^}]*\}")
_WORDS = re.compile(r"[^\W_]+")
#: Where the release's own words begin in a film's file name.
_RELEASE = re.compile(
    r"\b(?:19|20)\d\d\b|\b(?:\d{3,4}p|bluray|brrip|bdrip|webrip|web|dvdrip|hdtv|x26[45]|h26[45])\b",
    re.I,
)
#: Letters only Vietnamese has.
_VIETNAMESE = re.compile(r"[ăđơưạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹ]", re.I)


@dataclass(frozen=True)
class FoundSubtitle:
    """One subtitle found.

    Attributes:
        source: It, as a request names it.
        language: :data:`ENGLISH`, :data:`VIETNAMESE`, or ``""`` when it is another or unknown.
        name: What to call it: the file's name, or the track's.
    """

    source: LineSource
    language: str
    name: str


class SourceFinder:
    """Finds a film's subtitles and its name."""

    def find(self, film: FilmInfo) -> list[FoundSubtitle]:
        """Every subtitle beside ``film`` or inside it, files first."""
        return [*self._files(film.path), *self._tracks(film)]

    @staticmethod
    def title(path: Path) -> str:
        """The film's name out of its file name: up to the year or the release's words."""
        plain = re.sub(r"[._]+", " ", _BRACKETS.sub(" ", path.stem))
        cut = _RELEASE.search(plain)
        # A name that begins with one ("2012") keeps it.
        name = plain[: cut.start()] if cut and cut.start() > 0 else plain
        return " ".join(name.split()).strip(" -") or path.stem

    @classmethod
    def language_of(cls, path: Path) -> str:
        """The language of a subtitle file: what its name says, else what its letters show."""
        named = _CODES.get(path.stem.lower().replace("_", ".").rsplit(".", 1)[-1])
        if named:
            return named
        try:
            text = SubtitleText.decode(path.read_bytes()[:20_000])
        except OSError:
            return OTHER
        if len(_VIETNAMESE.findall(text)) > 20:
            return VIETNAMESE
        words = [word for word in _WORDS.findall(text.lower()) if word.isalpha()]
        common = sum(word in ("the", "you", "and", "is", "to") for word in words)
        return ENGLISH if common * 25 > len(words) else OTHER

    def _files(self, film: Path) -> list[FoundSubtitle]:
        title = set(_WORDS.findall(self.title(film).lower()))
        try:
            # By name whatever its capitals: the same order on every platform.
            beside = sorted(film.parent.iterdir(), key=lambda path: path.name.lower())
        except OSError:
            return []
        found = []
        for path in beside:
            if path.suffix.lower() not in SubtitleText.SUFFIXES:
                continue
            words = set(_WORDS.findall(re.sub(r"[._]+", " ", path.stem.lower())))
            if title and title <= words:
                found.append(
                    FoundSubtitle(
                        LineSource(FILE, path=path), self.language_of(path), path.name
                    )
                )
        return found

    @staticmethod
    def _tracks(film: FilmInfo) -> list[FoundSubtitle]:
        return [
            FoundSubtitle(
                LineSource(TRACK, track=track.index),
                _CODES.get(track.language.lower(), OTHER),
                " ".join(part for part in (track.language, track.title) if part)
                or f"#{track.index}",
            )
            for track in film.subtitles
        ]


class SourceReader:
    """Reads the lines of a subtitle, beside the film or inside it.

    Args:
        tool: Reads a track inside the film.
    """

    def __init__(self, tool: FilmTool) -> None:
        self._tool = tool

    def read(self, film: Path, source: LineSource) -> list[FilmLine]:
        """The lines of ``source``, cleaned, in the film's time.

        Raises:
            ProviderError: It cannot be read.
        """
        if source.kind == TRACK:
            lines = SubtitleText.of_rows(self._tool.subtitle(film, source.track))
        elif source.path is not None:
            try:
                lines = SubtitleText.read(source.path)
            except OSError as exc:
                raise ProviderError(str(exc)) from exc
        else:
            lines = []
        return LineCleaner().clean(lines)
