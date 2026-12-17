"""One sweep, start to end, on the collection thread: :class:`SweepJob`.

Read the collection (:class:`~.reader.PathReader`), count each topic's cards, plan
(:class:`~omnia.plugins.samples.sample.interview_prep.study_path.rules.UnlockPlanner`), write the plan as
one undo step (:class:`~.writer.PathWriter`) and build the map
(:class:`~omnia.plugins.samples.sample.interview_prep.study_path.report.ReportBuilder`), all inside one
collection op. After :meth:`SweepJob.run` returns, :attr:`SweepJob.plan`, :attr:`SweepJob.report`,
:attr:`SweepJob.budgets` and :attr:`SweepJob.news` hold what the feature persists and shows.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Optional

from omnia.core.components.services import CardHolds
from omnia.core.language.i18n import Text
from omnia.plugins.samples.sample.interview_prep.study_path.decks import DeckLayout
from omnia.plugins.samples.sample.interview_prep.study_path.report import (
    PathReport,
    ReportBuilder,
    UnlockNews,
)
from omnia.plugins.samples.sample.interview_prep.study_path.rules import (
    DailyBudget,
    PathGate,
    PathPlan,
    PathSnapshot,
    PathThresholds,
    Role,
    RoleMap,
    UnlockPlanner,
)
from omnia.plugins.samples.sample.interview_prep.study_path.sweep.reader import (
    PathReader,
)
from omnia.plugins.samples.sample.interview_prep.study_path.sweep.writer import (
    PathWriter,
)
from omnia.plugins.samples.sample.interview_prep.study_path.topics import (
    TopicParser,
    TopicTree,
)


@dataclass(frozen=True)
class SweepSetup:
    """What a sweep runs with: the settings as they are when it starts.

    Attributes:
        entries: Each note type Study Path is on: its role and its card templates' roles.
        rules: The thresholds.
        layout: The tracks and stage decks.
        prefix: The topic tag prefix.
        release_to_front: Opened cards go to the front of the new-card queue.
        lock_started: Notes already studied may gain locks.
        budgets: Each gated role's daily budget, as stored.
    """

    entries: Mapping[str, tuple[Any, Mapping[str, Any]]]
    rules: PathThresholds
    layout: DeckLayout
    prefix: str = "topic"
    release_to_front: bool = False
    lock_started: bool = False
    budgets: Mapping[Role, DailyBudget] = field(default_factory=dict)

    def reader(self, col: Any) -> PathReader:
        """A reader over this collection's note types (they may have changed since enable)."""
        note_types = PathReader.note_types(col, self.entries)
        return PathReader(
            RoleMap.of(self.entries, note_types),
            TopicParser(self.prefix),
            self.rules,
            CardHolds.now(),
        )


class SweepJob:
    """One sweep; build one per run (see the module docstring)."""

    def __init__(self, setup: SweepSetup) -> None:
        self._setup = setup
        self.plan = PathPlan()
        self.report: PathReport = PathReport.empty("empty")
        self.budgets: dict[Role, DailyBudget] = dict(setup.budgets)
        self.news: list[Text] = []
        self.snapshot: Optional[PathSnapshot] = None

    def run(self, col: Any, join_step: Optional[int] = None) -> Any:
        """Read, plan, write, report; return the ``OpChanges`` of the write.

        Args:
            col: The collection (inside a collection op).
            join_step: The undo step of the answer that asked for this sweep (see
                :meth:`~.writer.PathWriter.apply`).
        """
        setup = self._setup
        snapshot = setup.reader(col).read(col)
        self.snapshot = snapshot
        tree = TopicTree()
        for card in snapshot.cards:
            if card.role is not Role.NONE and not card.set_aside_by_user:
                tree.add(
                    card.topics,
                    card.role.value,
                    secure=card.secure,
                    started=card.reps > 0,
                )
        gate = PathGate(tree, setup.rules)
        remaining = {
            role: budget.remaining(snapshot.today)
            for role, budget in self.budgets.items()
        }
        self.plan = UnlockPlanner(
            gate,
            release_to_front=setup.release_to_front,
            lock_started=setup.lock_started,
        ).plan(snapshot, remaining)
        changes = PathWriter().apply(col, self.plan, join_step=join_step)
        self.budgets = {
            role: budget.spent(
                snapshot.today, len(self.plan.released_notes.get(role, []))
            )
            for role, budget in self.budgets.items()
        }
        if snapshot.cards:
            self.report = ReportBuilder(setup.layout, setup.prefix).build(
                snapshot, tree, gate, self.plan, self.budgets
            )
        else:
            self.report = PathReport.empty("empty", fsrs=snapshot.fsrs)
        self.news = UnlockNews().lines(self.plan, snapshot)
        return changes
