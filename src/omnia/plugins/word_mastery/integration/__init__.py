"""Memory Stages' Anki glue: the relation sweep and the answer overlay at review time.

Everything here runs against a live collection or reviewer, through
:mod:`omnia.core.anki_compat`:

* :mod:`.sweeper` — reads cards into the domain's value objects, sweeps, and applies the plan
  in one undoable step;
* :mod:`.answer_overlay` — what to draw on the card on screen, and the typed check.
"""

from __future__ import annotations

from omnia.plugins.word_mastery.integration.answer_overlay import (
    CLEAR_JS,
    OVERLAY_CSS,
    OVERLAY_LIB_JS,
    REMOVE_JS,
    AnswerOverlay,
)
from omnia.plugins.word_mastery.integration.sweeper import (
    MARK_KEY,
    STAGE_KEY,
    CardReader,
    CollectionSweeper,
    SweepRunner,
)

__all__ = [
    "CLEAR_JS",
    "MARK_KEY",
    "OVERLAY_CSS",
    "OVERLAY_LIB_JS",
    "REMOVE_JS",
    "STAGE_KEY",
    "AnswerOverlay",
    "CardReader",
    "CollectionSweeper",
    "SweepRunner",
]
