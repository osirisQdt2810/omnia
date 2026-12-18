"""A wave's eligible fields grouped into chunks (:class:`FieldBatchRunner`)."""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING

from omnia.plugins.intelligence.smart_notes.engine.batching.chunked.budget import (
    FieldBudget,
)
from omnia.plugins.intelligence.smart_notes.engine.batching.chunked.chunk_task import (
    ChunkTask,
)
from omnia.plugins.intelligence.smart_notes.engine.batching.chunked.protocol import (
    chunk_key,
)
from omnia.plugins.intelligence.smart_notes.engine.batching.contract import (
    FieldWork,
    WaveTask,
)
from omnia.plugins.intelligence.smart_notes.engine.batching.solo import SoloTask

if TYPE_CHECKING:
    from omnia.core.intelligence.providers import ProviderHub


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
