"""A wave's chunks run, and each note's result handed back (:class:`FieldBatchRunner`, :func:`run_wave`)."""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, Union

from omnia.core.components.logs import get_logger
from omnia.plugins.intelligence.smart_notes.engine.batching.budget import FieldBudget
from omnia.plugins.intelligence.smart_notes.engine.batching.chunk_task import ChunkTask
from omnia.plugins.intelligence.smart_notes.engine.batching.planning import (
    FieldWork,
    SoloTask,
    WaveTask,
)
from omnia.plugins.intelligence.smart_notes.engine.batching.protocol import chunk_key
from omnia.plugins.intelligence.smart_notes.engine.tools.pipeline import PipelineResult

if TYPE_CHECKING:
    from omnia.core.intelligence.providers import ProviderHub
    from omnia.core.system.concurrency.dispatch import Dispatch


logger = get_logger("smart_notes")


class FieldBatchRunner:
    """Groups a wave's eligible fields into one call per (field, provider, model, template).

    Everything else in the wave — media, tool chains, template-less fields, and any group that
    came out a single note wide — is planned as an ordinary :class:`SoloTask`, so turning
    batching on never changes how those fields are generated.
    """

    def __init__(
        self,
        providers: ProviderHub,
        *,
        notes_per_call: int,
        output_budget_tokens: int = 8192,
    ) -> None:
        self._providers = providers
        self._budget = FieldBudget(notes_per_call, output_tokens=output_budget_tokens)

    def plan(self, works: Sequence[FieldWork]) -> list[WaveTask]:
        """Return the wave's tasks, ordered by the first slot each answers for.

        Only notes whose gate already said "dispatch" are here at all: the block gate, the skip
        predicate and the overwrite rule ran on the driver thread before the wave was built
        (:meth:`~omnia.plugins.intelligence.smart_notes.engine.note_run.NoteRun.next_dispatch`), so
        "only notes that actually need the field enter a chunk" costs this method nothing.
        """
        tasks: list[WaveTask] = []
        groups: dict[tuple[str, ...], list[int]] = {}
        for index, work in enumerate(works):
            key = chunk_key(work.rule)
            if key is None:
                tasks.append(SoloTask(index, work))
            else:
                groups.setdefault(key, []).append(index)
        for key, indexes in groups.items():
            size = self._budget.size_for(key)
            for start in range(0, len(indexes), size):
                slots = indexes[start : start + size]
                if len(slots) == 1:
                    # A chunk of one is a solo call wearing an envelope: same round trip, more
                    # tokens, and a parse step that can only lose.
                    tasks.append(SoloTask(slots[0], works[slots[0]]))
                    continue
                tasks.append(
                    ChunkTask(
                        slots,
                        [works[index] for index in slots],
                        providers=self._providers,
                        budget=self._budget,
                        key=key,
                    )
                )
        # Nothing downstream depends on this (outcomes are addressed by slot), but it keeps a
        # sequentially dispatched wave running in the order the notes were selected.
        tasks.sort(key=lambda task: task.slots[0])
        return tasks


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
