"""The ``picture_text`` tool: fill a field with the words read off the pictures in another.

A field holding ``<img src="menu.png">`` gives its neighbour the words on that menu. The reading
is the omnia-infer endpoint's Text-in-pictures model
(:class:`~omnia.core.intelligence.providers.infer.ocr.InferPageReader`, ADR-148), the one picked
on its card in 🔑 Keys: the row's Provider and Model play no part.

**It gives the whole text or fails.** A picture that is missing, on the web or in a format the
model does not take raises
:class:`~omnia.plugins.intelligence.smart_notes.engine.tools.base.ToolError`, and so does a field
with no picture in it. Declining instead would let a run clear a field that follows its source
(:meth:`~omnia.plugins.intelligence.smart_notes.engine.note_run.NoteRun.commit`), and half of
the pictures' text would look complete.

Pure: no ``aqt``/``anki`` imports.

- ``params``: :class:`PictureTextParams`, the field with the pictures and their language.
- ``media``: :class:`FieldPictures`, a field's pictures read from the media folder.
- ``tool``: :class:`PictureTextTool`, the registered tool.
"""

from __future__ import annotations

from omnia.plugins.intelligence.smart_notes.toolbox.picture_text.media import (
    FieldPictures,
)
from omnia.plugins.intelligence.smart_notes.toolbox.picture_text.params import (
    PictureTextParams,
)
from omnia.plugins.intelligence.smart_notes.toolbox.picture_text.tool import (
    PictureTextTool,
)

__all__ = ["FieldPictures", "PictureTextParams", "PictureTextTool"]
