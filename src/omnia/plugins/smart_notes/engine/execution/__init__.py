"""Running a note type's rules over notes: one note, a wave of notes, the service over both.

Pure: no ``aqt``/``anki``; the provider hub arrives as an argument.

* :mod:`.service` — :class:`GenerationService`, which runs one rule, or a note's rules level by
  level;
* :mod:`.note_run` — :class:`NoteRun`, one note's level-by-level state: the gates, the chaining
  and the commit;
* :mod:`.batching` — one provider call for the same field across several notes, matched back by
  id.
"""

from __future__ import annotations

from omnia.plugins.smart_notes.engine.execution.batching import (
    SOLO_PLANNER,
    FieldBatchRunner,
    FieldWork,
    SoloPlanner,
    WavePlanner,
    WaveTask,
    run_wave,
)
from omnia.plugins.smart_notes.engine.execution.note_run import (
    BlockedField,
    FailedField,
    NoteRun,
)
from omnia.plugins.smart_notes.engine.execution.service import GenerationService

__all__ = [
    "SOLO_PLANNER",
    "BlockedField",
    "FailedField",
    "FieldBatchRunner",
    "FieldWork",
    "GenerationService",
    "NoteRun",
    "SoloPlanner",
    "WavePlanner",
    "WaveTask",
    "run_wave",
]
