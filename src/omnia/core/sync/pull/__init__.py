"""What the target asks for, what it would land on, and how far the pull has got.

* :mod:`.tree` — the offered decks as a tree, and what picking one of them means;
* :mod:`.selection` — the whole of what is being asked for: decks, the note types they drag
  along, and the settings;
* :mod:`.clash` — what a pull would land on top of, and what happens to a note that is on both;
* :mod:`.progress` — how far a pull has got and how much longer it has, as a value.
"""

from __future__ import annotations

from omnia.core.sync.pull.clash import (
    KEEP,
    OVERRIDE,
    Clashes,
    NoteTypeClash,
    find_clashes,
)
from omnia.core.sync.pull.progress import (
    DONE,
    DOWNLOADING,
    FAILED,
    IMPORTING,
    PREPARING,
    Progress,
    ProgressTracker,
    format_bytes,
    format_duration,
)
from omnia.core.sync.pull.selection import (
    DROPPED,
    IDLE,
    NEEDED,
    OfferSelection,
)
from omnia.core.sync.pull.tree import (
    PARTIAL,
    PICKED,
    UNPICKED,
    DeckNode,
    DeckRow,
    DeckSelection,
    DeckTree,
)

__all__ = [
    "DONE",
    "DOWNLOADING",
    "DROPPED",
    "FAILED",
    "IDLE",
    "IMPORTING",
    "KEEP",
    "NEEDED",
    "OVERRIDE",
    "PARTIAL",
    "PICKED",
    "PREPARING",
    "UNPICKED",
    "Clashes",
    "DeckNode",
    "DeckRow",
    "DeckSelection",
    "DeckTree",
    "NoteTypeClash",
    "OfferSelection",
    "Progress",
    "ProgressTracker",
    "find_clashes",
    "format_bytes",
    "format_duration",
]
