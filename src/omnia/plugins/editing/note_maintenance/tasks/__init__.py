"""The maintenance tasks: their contract, their registry, and the bundled ones.

* :mod:`.base` — the task contract: a :class:`NoteView` in, changed fields out, and the
  per-task settings model it validates;
* :mod:`.registry` — ``@register_task``, and the stored settings turned into tasks;
* one module per bundled task.

Importing this package must register every task (the ``@register_task`` decorator runs at
import). Add a line per task below as it is implemented; keep imports side-effect-only (class
definitions, no Anki work at import time). The tasks register in the order they are imported
here, which the architecture guard pins.
"""

from __future__ import annotations

from omnia.plugins.editing.note_maintenance.tasks.base import (
    MaintenanceTask,
    NoteView,
    OptionKind,
    TaskConfigBase,
)

# Registered tasks (each import runs its @register_task decorator). F401 "unused import" is
# expected here — these imports exist purely for their registration side effect, and the
# pyproject per-file-ignore for __init__.py already allows it.
from omnia.plugins.editing.note_maintenance.tasks.extract_audio_file_name import (
    ExtractAudioFileNameTask,
)
from omnia.plugins.editing.note_maintenance.tasks.fill_first_example import (
    FillFirstExampleTask,
)
from omnia.plugins.editing.note_maintenance.tasks.reformat_synonyms import (
    ReformatSynonymsTask,
)
from omnia.plugins.editing.note_maintenance.tasks.registry import (
    TASK_REGISTRY,
    build_tasks,
    register_task,
    registered_tasks,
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
