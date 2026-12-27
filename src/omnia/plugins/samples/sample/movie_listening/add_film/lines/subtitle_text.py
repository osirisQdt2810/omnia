"""Subtitle files read into lines (:class:`SubtitleText`): SubRip (.srt) and WebVTT (.vtt). Pure.

A file found beside a film is rarely tidy: a byte-order mark, an old Windows encoding, numbers
missing, a dot where SubRip has a comma. Only the time rows are relied on; what follows one, up to
a blank line or the next time row, is its text.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from pathlib import Path

from omnia.plugins.samples.sample.movie_listening.scene.fields.film_line import FilmLine

_CLOCK = r"(?:(\d+):)?(\d{1,2}):(\d{1,2})[.,](\d{1,3})"
_TIMES = re.compile(rf"^\s*{_CLOCK}\s*-->\s*{_CLOCK}")
#: Tried in turn; the last one reads any byte.
_ENCODINGS = ("utf-8-sig", "cp1258", "cp1252", "latin-1")


class SubtitleText:
    """Reads subtitle text."""

    #: The files offered beside a film.
    SUFFIXES = (".srt", ".vtt")

    @classmethod
    def read(cls, path: Path) -> list[FilmLine]:
        """The lines of the file at ``path``; none when it is not a subtitle."""
        return cls.parse(cls.decode(path.read_bytes()))

    @staticmethod
    def decode(data: bytes) -> str:
        """``data`` as text, whatever a subtitle editor saved it in."""
        if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
            return data.decode("utf-16", "replace")
        for encoding in _ENCODINGS:
            try:
                return data.decode(encoding)
            except UnicodeDecodeError:
                continue
        return data.decode("latin-1")  # pragma: no cover - latin-1 reads every byte

    @classmethod
    def parse(cls, text: str) -> list[FilmLine]:
        """The lines of subtitle ``text``, in time order."""
        rows: list[tuple[float, float, str]] = []
        times: tuple[float, float] | None = None
        said: list[str] = []

        def close() -> None:
            if times is not None and said:
                rows.append((*times, "\n".join(said)))

        for row in [*text.replace("\r\n", "\n").replace("\r", "\n").split("\n"), ""]:
            found = _TIMES.match(row)
            if found:
                # A file with no blank lines leaves the next one's number under this text.
                if said and said[-1].strip().isdigit() and len(said) > 1:
                    said.pop()
                close()
                groups = found.groups()
                times, said = (cls._seconds(groups[:4]), cls._seconds(groups[4:])), []
            elif row.strip():
                said.append(row.strip())
            elif said:
                close()
                times, said = None, []
        return cls.of_rows(rows)

    @staticmethod
    def of_rows(rows: Iterable[tuple[float, float, str]]) -> list[FilmLine]:
        """Lines from ``(start, end, text)`` rows (a track inside the film), in time order."""
        return sorted(
            (FilmLine(start, end, text) for start, end, text in rows if end > start),
            key=lambda line: (line.start, line.end),
        )

    @staticmethod
    def _seconds(parts: Iterable[str | None]) -> float:
        hours, minutes, seconds, fraction = (part or "0" for part in parts)
        return (
            int(hours) * 3600
            + int(minutes) * 60
            + int(seconds)
            + int(fraction.ljust(3, "0")) / 1000
        )
