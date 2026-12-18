"""A planned wave dispatched, and each task's outcomes put back in wave order (:func:`run_wave`)."""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, Union

from omnia.core.components.logs import get_logger

if TYPE_CHECKING:
    from omnia.core.system.concurrency.dispatch import Dispatch
    from omnia.plugins.intelligence.smart_notes.engine.batching.contract import WaveTask
    from omnia.plugins.intelligence.smart_notes.engine.tools.pipeline import (
        PipelineResult,
    )


logger = get_logger("smart_notes")


def run_wave(
    tasks: Sequence[WaveTask], slots: int, dispatch: Dispatch
) -> list[Union[PipelineResult, Exception]]:
    """Dispatch a planned wave and scatter each task's outcomes back into wave order.

    A task answers for one slot (an ordinary field) or several (a K-note chunk), so the wave is
    addressed by SLOT and never by position in the dispatch list. Every slot is filled before
    this returns, because a hole would reach ``NoteRun.commit`` as something that is neither a
    result nor an exception.

    A task that RAISED is attributed to every slot it owned. That is a last-resort net, not the
    normal route: a chunk resolves its own failures into per-note outcomes precisely so one bad
    response cannot be charged to K notes. The same goes for a task that answers with the wrong
    number of outcomes — a bug, but one that must surface as K explicit field errors rather than
    as content silently landing on the wrong note.
    """
    # Typed loosely for the fill: every slot is written before this returns, so no None
    # survives — but a partially built list cannot be typed as if it were already complete.
    outcomes: list[Any] = [None] * slots
    outcomes_by_task = dispatch.run([task.run for task in tasks])
    # strict: Dispatch promises one result per thunk, in order. A plain zip would SILENTLY
    # truncate a short return and leave those slots None — the very state the comment
    # above says cannot survive. Fail loudly instead of shipping a half-filled note.
    for task, produced in zip(tasks, outcomes_by_task, strict=True):
        if isinstance(produced, Exception):
            for slot in task.slots:
                outcomes[slot] = produced
            continue
        if len(produced) != len(task.slots):  # pragma: no cover - defensive
            broken = RuntimeError(
                f"generation task answered for {len(produced)} of "
                f"{len(task.slots)} fields"
            )
            logger.error("smart_notes: %s", broken)
            for slot in task.slots:
                outcomes[slot] = broken
            continue
        for slot, outcome in zip(task.slots, produced, strict=True):
            outcomes[slot] = outcome
    return outcomes
