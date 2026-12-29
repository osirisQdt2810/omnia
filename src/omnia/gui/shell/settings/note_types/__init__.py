"""A feature's Note types button: the note types and cards it gives settings of their own.

(ADR-090, ADR-098.)

- ``listing``: :class:`NoteTypeListing`, the popover's rows (note types, their cards under
  them), its badge and what can be added (pure).
- ``panel``: :class:`NoteTypePanel`, the feature's form edited for one note type or card: its
  rows, their values and the full copy a save keeps (pure).
- ``ops``: :class:`NoteTypeOps`, the ``note-type`` op that answers the page.
- ``named``: :class:`NamedSettingsOps`, the List button of a row: its named settings, one in use.
- ``item_sources``: :class:`ItemSourceOps`, what an ``item_sources`` row needs on a scope's
  form: its rules' code, checked and previewed on the note type's notes.
- ``template_marks``: :class:`TemplateMarkOps`, what its "Hide" can reach in the card templates:
  the fields it cannot hide, and the blocks each field can take with it.
"""

from omnia.gui.shell.settings.note_types.item_sources import ItemSourceOps
from omnia.gui.shell.settings.note_types.listing import (
    NoteTypeCards,
    NoteTypeListing,
    NoteTypeRow,
)
from omnia.gui.shell.settings.note_types.named import NamedSettingsOps
from omnia.gui.shell.settings.note_types.ops import NoteTypeOps
from omnia.gui.shell.settings.note_types.panel import NoteTypePanel
from omnia.gui.shell.settings.note_types.template_marks import TemplateMarkOps

__all__ = [
    "ItemSourceOps",
    "NamedSettingsOps",
    "NoteTypeCards",
    "NoteTypeListing",
    "NoteTypeOps",
    "NoteTypePanel",
    "NoteTypeRow",
    "TemplateMarkOps",
]
