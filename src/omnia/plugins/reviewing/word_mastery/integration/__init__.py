"""Memory Stages' Anki glue: the relation sweep, the answer overlay, the template bridge.

Everything here runs against a live collection or reviewer, through
:mod:`omnia.core.system.anki_compat`:

* ``sweeper`` — reads cards into the domain's value objects, sweeps, and applies the plan in
  one undoable step;
* ``sweep_schedule`` — when the sweeps run (profile open, a sync, an answer) and what each
  leaves for the next (the unlock count, the one-off catch-up);
* ``answer_overlay`` — what to draw on the card on screen, and the typed check;
* ``overlay_ops`` — the overlay wired into the web injector: drawn on the question, and the
  ops its panel sends;
* ``template_bridge`` — what a card template is told about the card on screen
  (``window.omniaMastery``), what it was told, and whose messages are taken;
* ``auto_flip_bridge`` — what Auto Flip will do with the card on screen, asked by name.
"""

from __future__ import annotations

from omnia.plugins.reviewing.word_mastery.integration.answer_overlay import (
    CLEAR_JS,
    OVERLAY_CSS,
    OVERLAY_LIB_JS,
    REMOVE_JS,
    AnswerOverlay,
)
from omnia.plugins.reviewing.word_mastery.integration.auto_flip_bridge import (
    AutoFlipBridge,
)
from omnia.plugins.reviewing.word_mastery.integration.sweeper import (
    MARK_KEY,
    STAGE_KEY,
    CardReader,
    CollectionSweeper,
    SweepRunner,
)
from omnia.plugins.reviewing.word_mastery.integration.template_bridge import mastery_js

__all__ = [
    "CLEAR_JS",
    "MARK_KEY",
    "OVERLAY_CSS",
    "OVERLAY_LIB_JS",
    "REMOVE_JS",
    "STAGE_KEY",
    "AnswerOverlay",
    "AutoFlipBridge",
    "CardReader",
    "CollectionSweeper",
    "SweepRunner",
    "mastery_js",
]
