"""The note's Lines, Words and Check fields (:class:`NoteLines`). Pure.

``Lines`` is what the learner reads and corrects in Anki's editor, one row a line::

    0:12.0 - 0:13.6 | The boat leaves at noon. | Thuyền đi vào buổi trưa.

``Words`` holds when each word begins, in hundredths of a second from the line's start, under the
line's own start time: a row moved or deleted takes nothing from the others, and a line whose
number of words changed falls back to the card's estimate. ``Check`` holds what to look at, by the
row's number. The card reads all three itself (``docs/samples/movie-listening/sample.md``).
"""

from __future__ import annotations

import html
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from omnia.plugins.samples.sample.movie_listening.add_film.lines.spoken import FilmLine

_BREAK = re.compile(r"</(?:div|p|li)>|<br[^>]*>|<(?:div|p|li)[^>]*>", re.I)
_TAG = re.compile(r"<[^>]*>")
_ROW = re.compile(
    r"^((?:\d+:)?\d+:\d+(?:\.\d+)?)\s*[-–—]\s*((?:\d+:)?\d+:\d+(?:\.\d+)?)\s*"
    r"\|\s*([^|]*?)\s*(?:\|\s*(.*))?$"
)


def clock(seconds: float, *, tenths: bool = True) -> str:
    """``seconds`` as ``m:ss.t`` (``h:mm:ss`` past an hour)."""
    units = round(max(0.0, seconds) * 10) if tenths else int(max(0.0, seconds)) * 10
    whole, tenth = divmod(units, 10)
    minutes, second = divmod(whole, 60)
    hours, minute = divmod(minutes, 60)
    text = f"{hours}:{minute:02d}:{second:02d}" if hours else f"{minute}:{second:02d}"
    return f"{text}.{tenth}" if tenths else text


@dataclass(frozen=True)
class NoteLines:
    """A scene's lines, in seconds of its clip.

    Attributes:
        lines: The lines, their times from the clip's start.
        checks: What to look at, by the line's position (from 0).
    """

    lines: tuple[FilmLine, ...]
    checks: Mapping[int, str]

    @classmethod
    def of_scene(
        cls, lines: Sequence[FilmLine], start: float, checks: Mapping[int, str]
    ) -> NoteLines:
        """``lines`` in film time, for a clip that begins at ``start``."""
        return cls(tuple(line.moved(-start) for line in lines), dict(checks))

    @property
    def lines_field(self) -> str:
        """The Lines field, as HTML."""
        return "<br>".join(self._row(line) for line in self.lines)

    @property
    def words_field(self) -> str:
        """The Words field: only the lines whose words are timed."""
        return "<br>".join(
            f"{clock(line.start)} = "
            + " ".join(
                str(max(0, round((at - line.start) * 100))) for at in line.starts
            )
            for line in self.lines
            if line.timed
        )

    @property
    def check_field(self) -> str:
        """The Check field."""
        return "<br>".join(
            f"{index + 1}: {html.escape(self.checks[index], quote=False)}"
            for index in sorted(self.checks)
        )

    @staticmethod
    def _row(line: FilmLine) -> str:
        text, vi = (
            html.escape(part.replace("|", " "), quote=False)
            for part in (line.text, line.vi)
        )
        times = f"{clock(line.start)} - {clock(line.end)}"
        return f"{times} | {text} | {vi}" if vi else f"{times} | {text}"

    @staticmethod
    def read(field: str) -> list[FilmLine]:
        """The lines of a Lines field as the learner left it; rows that do not read are left
        out, as on the card."""
        rows = html.unescape(_TAG.sub("", _BREAK.sub("\n", field)))
        lines = []
        for row in rows.replace("\xa0", " ").split("\n"):
            found = _ROW.match(row.strip())
            if found and found[3]:
                start, end = _seconds(found[1]), _seconds(found[2])
                lines.append(FilmLine(start, end, found[3], (found[4] or "").strip()))
        return lines


def _seconds(stamp: str) -> float:
    total = 0.0
    for part in stamp.split(":"):
        total = total * 60 + float(part)
    return total
