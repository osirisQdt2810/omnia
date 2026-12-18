"""Pair a trailing IPA group back onto the synonyms it belongs to.

:class:`ReformatSynonymsTask` and its settings (``rewrite``).

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from omnia.plugins.editing.note_maintenance.tasks.reformat_synonyms.rewrite import (
    ReformatSynonymsTask,
)

__all__ = ["ReformatSynonymsTask"]
