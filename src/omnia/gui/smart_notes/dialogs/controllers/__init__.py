"""Responsibility-grouped controllers for the Smart Notes dialog.

Each controller takes the shared :class:`~omnia.gui.smart_notes.dialogs.context.SmartNotesContext` and
exposes an ``ops() -> {op_name: handler}`` map the thin shell assembles into the ``pycmd``
handler dict. Composition over a god-class: the shell wires them together; the only
cross-controller dependency is authoring → graph (the prompt→graph classify fold).

Modules:

- ``ai_settings_link``: Smart Notes' way into the AI settings, and its own Model section.
- ``authoring``: The authoring controller: ✨ Auto-prompt, ✦ Improve (one + all), ▶ Preview.
- ``config``: The note-type config table controller: load, base-field, field-create, save,
  cancel.
- ``graph``: The two-way prompt↔graph dependency-sync controller (Features 1 & 2).
- ``transfer``: The Export / Import buttons: moving one note type's setup between collections.
- ``user_tools``: The Tools tab's controller: author, review, test, save and delete
  user-authored tools.
"""

from __future__ import annotations

from omnia.gui.smart_notes.dialogs.controllers.ai_settings_link import (
    AiSettingsLinkController,
)
from omnia.gui.smart_notes.dialogs.controllers.authoring import AuthoringController
from omnia.gui.smart_notes.dialogs.controllers.config import ConfigController
from omnia.gui.smart_notes.dialogs.controllers.graph import GraphController
from omnia.gui.smart_notes.dialogs.controllers.transfer import TransferController
from omnia.gui.smart_notes.dialogs.controllers.user_tools import UserToolsController

__all__ = [
    "AiSettingsLinkController",
    "AuthoringController",
    "ConfigController",
    "GraphController",
    "TransferController",
    "UserToolsController",
]
