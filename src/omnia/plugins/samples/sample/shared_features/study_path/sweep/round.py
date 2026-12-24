"""Every path's sweep in one collection op, written as one undo step: :class:`SweepRound`.

Study Path runs one path per group of note types that share settings (ADR-128). A round reads
each path, plans each against its own thresholds and budgets, writes all their plans at once
(one undo step, joining the answer that asked for it while that step is on top), then builds
each path's map. Each path stays a :class:`~.job.SweepJob`: what it opened, its budgets, its
map and its toast's lines are read off it afterwards (:attr:`SweepRound.jobs`).

A card our mark is on is a STRAY of a path when that path does not play it; it is a stray of
the round only when no path plays it, and then only the first path clears it, once: only the
first path looks for strays at all.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Optional

from omnia.plugins.samples.sample.shared_features.study_path.rules import PathPlan
from omnia.plugins.samples.sample.shared_features.study_path.sweep.job import (
    SweepJob,
)
from omnia.plugins.samples.sample.shared_features.study_path.sweep.writer import (
    PathWriter,
)


class SweepRound:
    """One sweep of every path; build one per run.

    Args:
        jobs: Each path's sweep, by path id, the default path first.
    """

    def __init__(self, jobs: Mapping[str, SweepJob]) -> None:
        self.jobs = dict(jobs)
        #: What the round wrote, every path's together (the runner logs its summary).
        self.plan = PathPlan()

    def run(self, col: Any, join_step: Optional[int] = None) -> Any:
        """Read and plan every path, write once, report each; return the ``OpChanges``.

        Args:
            col: The collection (inside a collection op).
            join_step: The undo step of the answer that asked for this sweep.
        """
        jobs = list(self.jobs.values())
        for index, job in enumerate(jobs):
            job.read(col, strays=index == 0)
        in_play = {
            card.card_id
            for job in jobs
            if job.snapshot is not None
            for card in job.snapshot.cards
        }
        if jobs:
            jobs[0].limit_strays(in_play)
        self.plan = PathPlan.joined(job.decide() for job in jobs)
        changes = PathWriter().apply(col, self.plan, join_step=join_step)
        for job in jobs:
            job.plan.keep_written(self.plan)
            job.conclude()
        return changes
