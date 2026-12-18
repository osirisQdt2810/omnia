"""Refill a plain example sentence from its clozed twin when the two have drifted apart.

:class:`FillFirstExampleTask` and its settings (``rewrite``).

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from omnia.plugins.editing.note_maintenance.tasks.fill_first_example.rewrite import (
    FillFirstExampleTask,
)

__all__ = ["FillFirstExampleTask"]
