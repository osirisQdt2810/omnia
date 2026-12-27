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
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from omnia.core.language.notes.tables import FieldRows, TimedLine, clock
from omnia.plugins.samples.sample.movie_listening.scene.fields.film_line import FilmLine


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
        return FieldRows.write(
            TimedLine(line.start, line.end, line.text, line.vi).row
            for line in self.lines
        )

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
    def read(field: str) -> list[FilmLine]:
        """The lines of a Lines field as the learner left it; rows that do not read are left
        out, as on the card."""
        return [
            FilmLine(line.start, line.end, line.text, line.vi)
            for line in TimedLine.read(field)
        ]
