"""One sweep, start to end, on the collection thread: :class:`SweepJob`.

Read the collection (:class:`~.reader.PathReader`), count each topic's cards, plan
(:class:`~omnia.plugins.samples.sample.shared_features.study_path.rules.UnlockPlanner`), write the plan as
one undo step (:class:`~.writer.PathWriter`) and build the map
(:class:`~omnia.plugins.samples.sample.shared_features.study_path.report.ReportBuilder`), all inside one
collection op. After :meth:`SweepJob.run` returns, :attr:`SweepJob.plan`, :attr:`SweepJob.report`,
:attr:`SweepJob.budgets` and :attr:`SweepJob.news` hold what the feature persists and shows.

That is one path's sweep. :class:`~.round.SweepRound` runs every path's in one op, through the
same steps one at a time (:meth:`SweepJob.read`, :meth:`SweepJob.decide`, the one write,
:meth:`SweepJob.conclude`), so all of them are one undo step.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Collection, Mapping
from dataclasses import dataclass, field
from typing import Any, Optional

from omnia.core.components.services import CardHolds
from omnia.core.language.i18n import Text
from omnia.plugins.samples.sample.shared_features.study_path.decks import DeckLayout
from omnia.plugins.samples.sample.shared_features.study_path.report import (
    PathReport,
    ReportBuilder,
    UnlockNews,
)
from omnia.plugins.samples.sample.shared_features.study_path.rules import (
    DailyBudget,
    PathGate,
    PathPlan,
    PathSnapshot,
    PathThresholds,
    Role,
    RoleMap,
    UnlockPlanner,
)
from omnia.plugins.samples.sample.shared_features.study_path.sweep.reader import (
    PathReader,
)
from omnia.plugins.samples.sample.shared_features.study_path.sweep.writer import (
    PathWriter,
)
from omnia.plugins.samples.sample.shared_features.study_path.topics import (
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
        mock_waits_on: What a Mock card waits for: practice, or the lessons on a two-stage
            path (ADR-128).
        mock_falls_back_to_lessons: A topic no practice card reaches gates its Mock cards on
            its lessons (a bundle's own path, ADR-128).
    """

    entries: Mapping[str, tuple[Any, Mapping[str, Any]]]
    rules: PathThresholds
    layout: DeckLayout
    prefix: str = "topic"
    release_to_front: bool = False
    lock_started: bool = False
    budgets: Mapping[Role, DailyBudget] = field(default_factory=dict)
    mock_waits_on: Role = Role.PRACTICE
    mock_falls_back_to_lessons: bool = False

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
        self._tree = TopicTree()
        self._gate: Optional[PathGate] = None

    def run(self, col: Any, join_step: Optional[int] = None) -> Any:
        """Read, plan, write, report; return the ``OpChanges`` of the write.

        Args:
            col: The collection (inside a collection op).
            join_step: The undo step of the answer that asked for this sweep (see
                :meth:`~.writer.PathWriter.apply`).
        """
        self.read(col)
        self.decide()
        changes = PathWriter().apply(col, self.plan, join_step=join_step)
        self.conclude()
        return changes

    def read(self, col: Any, *, strays: bool = True) -> PathSnapshot:
        """Read the collection into :attr:`snapshot` (our marks outside its note types too,
        with ``strays``: :meth:`~.reader.PathReader.read`)."""
        self.snapshot = self._setup.reader(col).read(col, strays=strays)
        return self.snapshot

    def limit_strays(self, in_play: Collection[int]) -> None:
        """Leave as strays only the marked cards no path plays (``in_play``): another path's
        cards are its own to plan."""
        snapshot = self._read()
        strays = tuple(c for c in snapshot.strays if c.card_id not in in_play)
        self.snapshot = dataclasses.replace(snapshot, strays=strays)

    def decide(self) -> PathPlan:
        """Count each topic's cards and plan, within today's budgets: :attr:`plan`."""
        snapshot = self._read()
        tree = TopicTree()
        for card in snapshot.cards:
            if card.role is not Role.NONE and not card.set_aside_by_user:
                tree.add(
                    card.topics,
                    card.role.value,
                    secure=card.secure,
                    started=card.reps > 0,
                )
        self._tree = tree
        self._gate = PathGate(
            tree,
            self._setup.rules,
            mock_waits_on=self._setup.mock_waits_on,
            mock_falls_back_to_lessons=self._setup.mock_falls_back_to_lessons,
        )
        remaining = {
            role: budget.remaining(snapshot.today)
            for role, budget in self.budgets.items()
        }
        self.plan = UnlockPlanner(
            self._gate,
            release_to_front=self._setup.release_to_front,
            lock_started=self._setup.lock_started,
        ).plan(snapshot, remaining)
        return self.plan

    def conclude(self) -> None:
        """After the write: spend the budgets, build the map and the toast's lines."""
        setup, snapshot = self._setup, self._read()
        self.budgets = {
            role: budget.spent(
                snapshot.today, len(self.plan.released_notes.get(role, []))
            )
            for role, budget in self.budgets.items()
        }
        if snapshot.cards:
            assert self._gate is not None, "concluded before deciding"
            self.report = ReportBuilder(setup.layout, setup.prefix).build(
                snapshot, self._tree, self._gate, self.plan, self.budgets
            )
        else:
            self.report = PathReport.empty("empty", fsrs=snapshot.fsrs)
        self.news = UnlockNews().lines(self.plan, snapshot)

    def _read(self) -> PathSnapshot:
        """The snapshot :meth:`read` took (every other step comes after it)."""
        assert self.snapshot is not None, "a sweep step before its read"
        return self.snapshot
