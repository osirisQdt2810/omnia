"""The maintenance tasks: their contract, their registry, and one subpackage per bundled task.

Importing this package must register every task (the ``@register_task`` decorator runs at
import): it imports the bundled tasks in the order below, which the architecture guard pins
(``PINNED_TASKS``). Keep the task packages side-effect-only (class definitions, no Anki work at
import time).

Modules:

- ``contract``: The task contract: a :class:`NoteView` in, changed fields out, and the per-task
  settings model it validates.
- ``extract_audio_file_name``: Copy the bare filename out of an Anki ``[sound:…]`` reference
  into a plain-text field.
- ``fill_first_example``: Refill a plain example sentence from its clozed twin when the two have
  drifted apart.
- ``reformat_synonyms``: Pair a trailing IPA group back onto the synonyms it belongs to.
- ``registry``: ``@register_task``, and the stored settings turned into tasks.
- ``replace_text_all_fields``: Find and replace a literal string across every field of a note.
- ``strip_ipa``: Strip the IPA transcription out of a comma-separated word list.
"""

from __future__ import annotations

from omnia.plugins.editing.note_maintenance.tasks.contract import (
    MaintenanceTask,
    NoteView,
    OptionKind,
    TaskConfigBase,
)
from omnia.plugins.editing.note_maintenance.tasks.registry import (
    TASK_REGISTRY,
    build_tasks,
    register_task,
    registered_tasks,
)

# isort: split
# The bundled tasks, in their registration order (PINNED_TASKS).
from omnia.plugins.editing.note_maintenance.tasks.extract_audio_file_name import (
    ExtractAudioFileNameTask,
)
from omnia.plugins.editing.note_maintenance.tasks.fill_first_example import (
    FillFirstExampleTask,
)
from omnia.plugins.editing.note_maintenance.tasks.reformat_synonyms import (
    ReformatSynonymsTask,
)
from omnia.plugins.editing.note_maintenance.tasks.replace_text_all_fields import (
    ReplaceTextAllFieldsTask,
)
from omnia.plugins.editing.note_maintenance.tasks.strip_ipa import StripIpaTask

__all__ = [
    "TASK_REGISTRY",
    "ExtractAudioFileNameTask",
    "FillFirstExampleTask",
    "MaintenanceTask",
    "NoteView",
    "OptionKind",
    "ReformatSynonymsTask",
    "ReplaceTextAllFieldsTask",
    "StripIpaTask",
    "TaskConfigBase",
    "build_tasks",
    "register_task",
    "registered_tasks",
]
