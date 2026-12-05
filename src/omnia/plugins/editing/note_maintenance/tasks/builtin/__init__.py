"""The maintenance tasks Omnia ships, one module each.

Importing this package registers every one of them (``@register_task`` runs at import), in the
order of the imports below, which the architecture guard pins (``PINNED_TASKS``). Keep imports
side-effect-only (class definitions, no Anki work at import time).

Modules:

- ``extract_audio_file_name``: Copy the bare filename out of an Anki ``[sound:…]`` reference
  into a plain-text field.
- ``fill_first_example``: Refill a plain example sentence from its clozed twin when the two have
  drifted apart.
- ``reformat_synonyms``: Pair a trailing IPA group back onto the synonyms it belongs to.
- ``replace_text_all_fields``: Find and replace a literal string across every field of a note.
- ``strip_ipa``: Strip the IPA transcription out of a comma-separated word list.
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
