"""Copy the bare filename out of an Anki ``[sound:…]`` reference into a plain-text field.

:class:`ExtractAudioFileNameTask` and its settings (``rewrite``).

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from omnia.plugins.editing.note_maintenance.tasks.extract_audio_file_name.rewrite import (
    ExtractAudioFileNameTask,
)

__all__ = ["ExtractAudioFileNameTask"]
