"""A field that holds one row a line, its parts between bars.

Pure: no ``aqt``/``anki``. What the learner reads and corrects in Anki's editor, whatever tags the
editor wrote it with.

- ``field_rows``: :class:`FieldRows`, a field cut into rows and a row into parts, and back.
- ``timed_lines``: :class:`TimedLine`, ``start - end | English | Vietnamese``; :func:`clock`.
"""

from __future__ import annotations

from omnia.core.language.notes.tables.field_rows import FieldRows
from omnia.core.language.notes.tables.timed_lines import TimedLine, clock

__all__ = ["FieldRows", "TimedLine", "clock"]
