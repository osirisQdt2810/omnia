"""What a note made elsewhere holds of a tape. Pure.

- ``old_note``: :class:`OldNoteReader`, a note's fields told apart by what is in them.
- ``rows``: :class:`LetteredRows`, the lines of a script, by their letters.
"""

from __future__ import annotations

from omnia.plugins.samples.sample.dictation_notebook.add_tapes.reading.old_note import (
    OldLine,
    OldNoteReader,
    OldTape,
)
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.reading.rows import (
    LetteredRows,
)

__all__ = ["LetteredRows", "OldLine", "OldNoteReader", "OldTape"]
