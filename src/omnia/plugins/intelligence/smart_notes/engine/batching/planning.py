"""What one dependency level's work is grouped into: field work, wave and solo tasks, planners."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Protocol, Union

from omnia.plugins.intelligence.smart_notes.engine.tools.pipeline import PipelineResult

if TYPE_CHECKING:
    from omnia.plugins.intelligence.smart_notes.config import SmartNotesFieldRule


@dataclass(frozen=True)
class FieldWork:
    """One field of one note, ready to run: the rule, its frozen inputs, and the solo route.

    ``solo`` is the field's ordinary route — its whole tool chain, through the pipeline, exactly
    as it runs when nothing is batched. Carrying it on the work item (rather than letting the
    batching layer reach for a pipeline) is what lets every fallback in this module be "just run
    it the normal way", and what keeps :class:`SoloPlanner` dependency-free.
    """

    rule: SmartNotesFieldRule
    fields: Mapping[str, str]
    note_id: int
    solo: Callable[[], PipelineResult]


class WaveTask(ABC):
    """One dispatchable unit of a wave, and the wave slots whose outcomes it answers for.

    A task is what reaches the :class:`~omnia.core.system.concurrency.dispatch.Dispatch`. It
    answers for one slot (the ordinary case) or for several (a chunk), which is the whole reason
    the wave is addressed by slot rather than by position in the dispatch list.
    """

    def __init__(self, slots: Sequence[int]) -> None:
        self.slots: tuple[int, ...] = tuple(slots)

    @abstractmethod
    def run(self) -> list[Union[PipelineResult, Exception]]:
        """Produce one outcome per entry of :attr:`slots`, in that same order."""


class SoloTask(WaveTask):
    """One field, one round trip: the pre-batching behaviour, unchanged."""

    def __init__(self, slot: int, work: FieldWork) -> None:
        super().__init__((slot,))
        self._work = work

    def run(self) -> list[Union[PipelineResult, Exception]]:
        """Run the field's own tool chain. A raise is caught by the dispatch, as before."""
        return [self._work.solo()]


class WavePlanner(Protocol):
    """Turns a wave's field work into the tasks a dispatch actually runs."""

    def plan(self, works: Sequence[FieldWork]) -> list[WaveTask]:
        """Return tasks covering every index of ``works`` exactly once."""
        ...  # pragma: no cover - protocol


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
