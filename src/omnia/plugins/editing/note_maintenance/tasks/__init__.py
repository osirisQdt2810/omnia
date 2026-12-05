"""The maintenance tasks: their contract, their registry, and the bundled ones.

* :mod:`.base` — the task contract: a :class:`NoteView` in, changed fields out, and the
  per-task settings model it validates;
* :mod:`.registry` — ``@register_task``, and the stored settings turned into tasks;
* :mod:`.builtin` — the bundled tasks, one module each.

Importing this package must register every task (the ``@register_task`` decorator runs at
import): importing :mod:`.builtin` registers the bundled ones, in the order it imports them,
which the architecture guard pins.
"""

from __future__ import annotations

from omnia.plugins.editing.note_maintenance.tasks.base import (
    MaintenanceTask,
    NoteView,
    OptionKind,
    TaskConfigBase,
)
from omnia.plugins.editing.note_maintenance.tasks.builtin import (
    ExtractAudioFileNameTask,
    FillFirstExampleTask,
    ReformatSynonymsTask,
    ReplaceTextAllFieldsTask,
    StripIpaTask,
)
from omnia.plugins.editing.note_maintenance.tasks.registry import (
    TASK_REGISTRY,
    build_tasks,
    register_task,
    registered_tasks,
)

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
