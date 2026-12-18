"""Tools another plugin offers Smart Notes, run like its own.

:class:`ContributedTools` (``tool``) reads what plugins publish under
``smart_notes.tool.<name>`` and wraps each as a :class:`ContributedTool`.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from omnia.plugins.intelligence.smart_notes.toolbox.contributed.tool import (
    ContributedTool,
    ContributedTools,
)

__all__ = ["ContributedTool", "ContributedTools"]
