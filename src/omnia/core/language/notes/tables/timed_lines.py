"""One line of a sound or a film with its times, as a row of a field (:class:`TimedLine`, pure)::

0:12.0 - 0:13.6 | The boat leaves at noon. | Thuyền đi vào buổi trưa.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import ClassVar

from omnia.core.language.notes.tables.field_rows import FieldRows


def clock(seconds: float, *, tenths: bool = True) -> str:
    """``seconds`` as ``m:ss.t`` (``h:mm:ss`` past an hour)."""
    units = round(max(0.0, seconds) * 10) if tenths else int(max(0.0, seconds)) * 10
    whole, tenth = divmod(units, 10)
    minutes, second = divmod(whole, 60)
    hours, minute = divmod(minutes, 60)
    text = f"{hours}:{minute:02d}:{second:02d}" if hours else f"{minute}:{second:02d}"
    return f"{text}.{tenth}" if tenths else text


@dataclass(frozen=True)
class TimedLine:
    """What is said between two moments, in seconds, and its translation (``""``: none)."""

    start: float
    end: float
    text: str
    vi: str = ""

    _ROW: ClassVar[re.Pattern[str]] = re.compile(
        r"^((?:\d+:)?\d+:\d+(?:\.\d+)?)\s*[-–—]\s*((?:\d+:)?\d+:\d+(?:\.\d+)?)\s*"
        r"\|\s*([^|]*?)\s*(?:\|\s*(.*))?$"
    )

    @property
    def row(self) -> str:
        """The line as a row."""
        said = (self.text, self.vi) if self.vi else (self.text,)
        return FieldRows.join((f"{clock(self.start)} - {clock(self.end)}", *said))

    @classmethod
    def read(cls, field: str) -> list[TimedLine]:
        """The lines of ``field`` as the learner left it; a row that does not read is left out."""
        found = (cls._ROW.match(row) for row in FieldRows.read(field))
        return [
            cls(cls._seconds(m[1]), cls._seconds(m[2]), m[3], (m[4] or "").strip())
            for m in found
            if m and m[3]
        ]

    @staticmethod
    def _seconds(stamp: str) -> float:
        total = 0.0
        for part in stamp.split(":"):
            total = total * 60 + float(part)
        return total
