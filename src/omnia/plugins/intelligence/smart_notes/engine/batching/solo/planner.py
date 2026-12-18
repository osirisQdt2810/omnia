"""One task per field: the pre-batching path (:class:`SoloPlanner`, :class:`SoloTask`)."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Union

from omnia.plugins.intelligence.smart_notes.engine.batching.contract import (
    FieldWork,
    WaveTask,
)
from omnia.plugins.intelligence.smart_notes.engine.tools.pipeline import PipelineResult


class SoloTask(WaveTask):
    """One field, one round trip: the pre-batching behaviour, unchanged."""

    def __init__(self, slot: int, work: FieldWork) -> None:
        super().__init__((slot,))
        self._work = work

    def run(self) -> list[Union[PipelineResult, Exception]]:
        """Run the field's own tool chain. A raise is caught by the dispatch, as before."""
        return [self._work.solo()]


class SoloPlanner:
    """One task per field — the pre-batching path, and exactly what ``K = 1`` means.

    Costs nothing and knows nothing: no provider, no envelope, no id matching. Batching ships
    ON (``OMNIA_SMART_NOTES_BATCHING`` defaults to 10), so this is what ``-1`` restores rather
    than what most users run. It stays a genuinely separate path so that turning batching off
    yields the code that existed before it, not a batching path narrowed to a width of one.
    """

    def plan(self, works: Sequence[FieldWork]) -> list[WaveTask]:
        """Wrap every field in its own task, in wave order."""
        return [SoloTask(index, work) for index, work in enumerate(works)]


# Stateless, so one shared instance serves every caller.
SOLO_PLANNER = SoloPlanner()
