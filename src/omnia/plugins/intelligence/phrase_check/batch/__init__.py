"""Phrase Check's "Fix phrases…" in the Browser: the rules run over the selected notes.

* :mod:`.menu` — :class:`FixPhrasesMenu`, the entry in the Browser's Notes menu and right-click
  menu;
* :mod:`.action` — :class:`FixPhrasesAction`, one run from the press to the summary, each step
  on its own thread;
* :mod:`.run` — :class:`FixRun`, the notes checked against their rules (pure, off the main
  thread);
* :mod:`.writer` — :class:`FixWriter`, the fixes written as one undo step.

What a rule writes is decided by :mod:`..fixing`; this package reads, checks and writes.
"""

from __future__ import annotations

from omnia.plugins.intelligence.phrase_check.batch.action import (
    UNDO_LABEL,
    FixPhrasesAction,
)
from omnia.plugins.intelligence.phrase_check.batch.menu import FixPhrasesMenu
from omnia.plugins.intelligence.phrase_check.batch.run import (
    FixPlan,
    FixRun,
    NoteSnapshot,
    PlannedFix,
)
from omnia.plugins.intelligence.phrase_check.batch.writer import FixWriter

__all__ = [
    "UNDO_LABEL",
    "FixPhrasesAction",
    "FixPhrasesMenu",
    "FixPlan",
    "FixRun",
    "FixWriter",
    "NoteSnapshot",
    "PlannedFix",
]
