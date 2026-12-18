"""Find and replace a literal string across every field of a note.

:class:`ReplaceTextAllFieldsTask` and its settings (``rewrite``).

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from omnia.plugins.editing.note_maintenance.tasks.replace_text_all_fields.rewrite import (
    ReplaceTextAllFieldsTask,
)

__all__ = ["ReplaceTextAllFieldsTask"]
