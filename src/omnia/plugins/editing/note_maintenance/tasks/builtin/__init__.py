"""The maintenance tasks Omnia ships, one module each.

Importing this package registers every one of them (``@register_task`` runs at import), in the
order of the imports below, which the architecture guard pins (``PINNED_TASKS``). Keep imports
side-effect-only (class definitions, no Anki work at import time).
"""

from __future__ import annotations

from omnia.plugins.editing.note_maintenance.tasks.builtin.extract_audio_file_name import (
    ExtractAudioFileNameTask,
)
from omnia.plugins.editing.note_maintenance.tasks.builtin.fill_first_example import (
    FillFirstExampleTask,
)
from omnia.plugins.editing.note_maintenance.tasks.builtin.reformat_synonyms import (
    ReformatSynonymsTask,
)
from omnia.plugins.editing.note_maintenance.tasks.builtin.replace_text_all_fields import (
    ReplaceTextAllFieldsTask,
)
from omnia.plugins.editing.note_maintenance.tasks.builtin.strip_ipa import StripIpaTask

__all__ = [
    "ExtractAudioFileNameTask",
    "FillFirstExampleTask",
    "ReformatSynonymsTask",
    "ReplaceTextAllFieldsTask",
    "StripIpaTask",
]
