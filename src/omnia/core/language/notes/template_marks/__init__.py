"""The marks that say which block of a card template shows which field, written by Omnia.

A back's template marks a field's block ``data-omnia-field="<field>"`` so a feature can find it
on the card (Voice Answer's "Hide" folds it), and ``data-omnia-field-also="<field>:<field>"``
whatever hides and shows with it. Omnia owns those marks: from a template's source and what
should be marked, :class:`TemplateMarks` gives the source with exactly those marks, every other
character as it was, so giving it its own answer changes nothing.

Modules (pure stdlib, no ``aqt``/``anki`` imports):

- ``source``: :class:`~.source.TemplateSource`, a template read as a browser would.
- ``blocks``: :class:`~.blocks.TemplateBlocks`, the blocks of one and how each is named.
- ``back``: :class:`~.back.TemplateMarks`, the marks read and written.
"""

from __future__ import annotations

from omnia.core.language.notes.template_marks.back import (
    ALSO,
    MARK,
    MarkState,
    TemplateMarks,
)
from omnia.core.language.notes.template_marks.blocks import TemplateBlock

__all__ = ["ALSO", "MARK", "MarkState", "TemplateBlock", "TemplateMarks"]
