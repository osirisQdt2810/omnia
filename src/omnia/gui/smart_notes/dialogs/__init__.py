"""Smart Notes' page and dialogs: the per-note-type table (drawn in its pane, or as a window of
its own) and the one-off custom-prompt palette."""

from __future__ import annotations

from omnia.gui.smart_notes.dialogs.page import SmartNotesPage
from omnia.gui.smart_notes.dialogs.prompt import CustomPromptDialog
from omnia.gui.smart_notes.dialogs.studio import SmartNotesDialog

__all__ = ["CustomPromptDialog", "SmartNotesDialog", "SmartNotesPage"]
