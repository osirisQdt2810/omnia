"""A feature's Note types button: the note types it gives settings of their own (ADR-090).

- ``listing``: :class:`NoteTypeListing`, the popover's rows, its badge and the note types to
  add (pure).
- ``panel``: :class:`NoteTypePanel`, the feature's form edited for one note type: its rows,
  their values and the values worth storing (pure).
- ``ops``: :class:`NoteTypeOps`, the ``note-type`` op that answers the page.
"""

from omnia.gui.shell.settings.note_types.listing import NoteTypeListing, NoteTypeRow
from omnia.gui.shell.settings.note_types.ops import NoteTypeOps
from omnia.gui.shell.settings.note_types.panel import NoteTypePanel

__all__ = ["NoteTypeListing", "NoteTypeOps", "NoteTypePanel", "NoteTypeRow"]
