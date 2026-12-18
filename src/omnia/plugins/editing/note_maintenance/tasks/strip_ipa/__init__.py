"""Strip the IPA transcription out of a comma-separated word list.

:class:`StripIpaTask` and its settings (``rewrite``).

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from omnia.plugins.editing.note_maintenance.tasks.strip_ipa.rewrite import (
    StripIpaTask,
)

__all__ = ["StripIpaTask"]
