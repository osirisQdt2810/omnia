"""Whether a note may open: its topics learned (practice) or practiced (mock).

Pure: no ``aqt``/``anki`` import.

* A **practice** note opens when every topic it is tagged with is learned: at that topic, at
  least the learned share of its learn cards are secure.
* A **mock** card opens when every topic is practiced, the same test on the practice cards; on a
  two-stage path (no card practices, ADR-128) when every topic is learned instead. On a
  bundle's own path a topic no practice card reaches is learned instead too, even once another
  topic's cards practice: there, a learner giving one card the practice role must not let every
  other topic's Mock cards through with no lesson secure (``mock_falls_back_to_lessons``).
* A topic that holds others (a section of techniques, a track of sections: tags go as deep as a
  collection wants) is through only when the share is met across it AND every topic under it
  that has such cards is through too. A Mock card tagged with a section therefore waits for
  every technique of the section; one tagged with a track, for every section of the track.
* A topic no learn card (or practice card, for a mock) reaches does not gate: there is nothing
  to wait for, and it is usually a tag typed differently on the two note types, which the map
  says ("no lessons for this topic").
* A note with no topic tags is open.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from omnia.plugins.samples.sample.shared_features.study_path.rules.roles import Role
from omnia.plugins.samples.sample.shared_features.study_path.rules.thresholds import (
    PathThresholds,
)
from omnia.plugins.samples.sample.shared_features.study_path.topics import (
    TopicPath,
    TopicStatus,
    TopicTree,
)


@dataclass(frozen=True)
class NoteVerdict:
    """What the gate says of one note's cards of one role.

    Attributes:
        ready: Every topic that gates is through.
        missing: The topics still in the way, sorted.
        unmatched: The topics nothing gates on (no learn, or practice, cards), sorted.
        deficit: How many more cards must become secure across ``missing``.
    """

    ready: bool
    missing: tuple[TopicPath, ...] = ()
    unmatched: tuple[TopicPath, ...] = ()
    deficit: int = 0


class PathGate:
    """Reads the tree against the thresholds: each topic's status, each note's verdict.

    Args:
        tree: The topic tree of one path.
        rules: That path's thresholds.
        mock_waits_on: What a mock card waits for: practice (a three-stage path), or the
            lessons (a two-stage one).
        mock_falls_back_to_lessons: On a three-stage path, a topic no practice card reaches
            gates its mock cards on its lessons (a bundle's own path), instead of not gating
            them at all (the default path, as it always has).
    """

    def __init__(
        self,
        tree: TopicTree,
        rules: PathThresholds,
        *,
        mock_waits_on: Role = Role.PRACTICE,
        mock_falls_back_to_lessons: bool = False,
    ) -> None:
        self._tree = tree
        self._rules = rules
        self._mock_waits_on = mock_waits_on
        self._mock_falls_back = mock_falls_back_to_lessons
        # Per (topic, kind): through, and the cards still to secure. A group asks each of its
        # children once, so a deep tree is read once per sweep.
        self._through: dict[tuple[TopicPath, str], bool] = {}
        self._deficits: dict[tuple[TopicPath, str], int] = {}

    @property
    def rules(self) -> PathThresholds:
        """The thresholds it reads with."""
        return self._rules

    @property
    def mock_waits_on(self) -> Role:
        """What a mock card waits for: practice, or the lessons on a two-stage path."""
        return self._mock_waits_on

    def waits_on(self, role: Role, topic: TopicPath) -> Role:
        """The role whose secure cards at ``topic`` a note of ``role`` waits for: practice
        waits on the lessons, a mock on :attr:`mock_waits_on` (on the lessons where no practice
        card reaches ``topic``, with ``mock_falls_back_to_lessons``)."""
        kind = self._source(topic, self._kind(role))
        return Role.PRACTICE if kind == _PRACTICE else Role.LEARN

    def ready(self, topic: TopicPath, role: Role) -> bool:
        """Whether ``topic`` lets a note of ``role`` open (it and each topic under it)."""
        return self._is_through(topic, self._kind(role))

    def learned(self, topic: TopicPath) -> bool:
        """Enough of ``topic``'s learn cards are secure, in it and in each topic under it."""
        return self._is_through(topic, _LEARN)

    def practiced(self, topic: TopicPath) -> bool:
        """Enough of ``topic``'s practice cards are secure, in it and in each topic under it."""
        return self._is_through(topic, _PRACTICE)

    def deficit(self, topic: TopicPath, role: Role) -> int:
        """How many more cards must become secure before ``topic`` lets a note of ``role`` open.

        The larger of what the whole topic still needs and what the topics under it need
        between them (each of them must be through as well).
        """
        return self._deficit(topic, self._kind(role))

    def gating(self, topic: TopicPath, role: Role) -> tuple[int, int, float]:
        """``(secure, total, share)`` across ``topic`` of the cards a note of ``role`` waits on."""
        return self._counts(topic, self._kind(role))

    def counts(self, topic: TopicPath, kind: Role) -> tuple[int, int, float]:
        """``(secure, total, share)`` across ``topic`` of its ``kind`` cards (learn or
        practice), whatever waits on them."""
        return self._counts(topic, _PRACTICE if kind is Role.PRACTICE else _LEARN)

    def shortfall(self, topic: TopicPath, kind: Role) -> int:
        """How many more of ``topic``'s ``kind`` cards (learn or practice) must become secure
        for it to be through on them, as :meth:`deficit` counts."""
        return self._deficit(topic, _PRACTICE if kind is Role.PRACTICE else _LEARN)

    def _kind(self, role: Role) -> str:
        """What a note of ``role`` waits on: :data:`_LEARN`, :data:`_PRACTICE`, or
        :data:`_MOCK` (practice, else the lessons, read at each topic)."""
        if role is not Role.MOCK or self._mock_waits_on is Role.LEARN:
            return _LEARN
        return _MOCK if self._mock_falls_back else _PRACTICE

    def _source(self, topic: TopicPath, kind: str) -> str:
        """The cards ``kind`` counts at ``topic``: :data:`_LEARN` or :data:`_PRACTICE`."""
        if kind != _MOCK:
            return kind
        return _PRACTICE if self._tree.tally(topic).practice_total else _LEARN

    def _deficit(self, topic: TopicPath, kind: str) -> int:
        key = (topic, kind)
        if key not in self._deficits:
            secure, total, share = self._counts(topic, kind)
            own = self._rules.deficit(secure, total, share)
            below = sum(
                self._deficit(kid, kind)
                for kid in self._tree.children(topic)
                if self._counts(kid, kind)[1]
            )
            self._deficits[key] = max(own, below)
        return self._deficits[key]

    def _is_through(self, topic: TopicPath, kind: str) -> bool:
        key = (topic, kind)
        if key not in self._through:
            secure, total, share = self._counts(topic, kind)
            self._through[key] = self._rules.met(secure, total, share) and all(
                self._is_through(kid, kind)
                for kid in self._tree.children(topic)
                if self._counts(kid, kind)[1]
            )
        return self._through[key]

    def _counts(self, topic: TopicPath, kind: str) -> tuple[int, int, float]:
        t = self._tree.tally(topic)
        if self._source(topic, kind) == _PRACTICE:
            return t.practice_secure, t.practice_total, self._rules.practiced_share
        return t.learn_secure, t.learn_total, self._rules.learned_share

    def status(self, topic: TopicPath) -> TopicStatus:
        """Where ``topic`` stands, as the map words it."""
        t = self._tree.tally(topic)
        if self.waits_on(Role.MOCK, topic) is Role.PRACTICE:
            learned = self.learned(topic) or (
                t.learn_total == 0 and t.practice_total > 0
            )
            if learned and self.practiced(topic):
                return TopicStatus.MOCK_READY if t.mock_total else TopicStatus.PRACTICED
        elif t.mock_total and self.learned(topic):
            return TopicStatus.MOCK_READY  # its Mock waits on the lessons here
        if self.learned(topic):
            return TopicStatus.LEARNED
        if t.learn_started or t.practice_started:
            return TopicStatus.LEARNING
        return TopicStatus.NEW

    def verdict(self, topics: Iterable[TopicPath], role: Role) -> NoteVerdict:
        """Whether a note tagged ``topics`` may open its cards of ``role``."""
        if not role.gated:
            return NoteVerdict(True)
        kind = self._kind(role)
        missing, unmatched, deficit = [], [], 0
        for topic in sorted(set(topics)):
            if self._counts(topic, kind)[1] == 0:
                unmatched.append(topic)
            elif not self._is_through(topic, kind):
                missing.append(topic)
                deficit += self.deficit(topic, role)
        return NoteVerdict(not missing, tuple(missing), tuple(unmatched), deficit)


#: What a topic is through on: its learn cards (practice waits on it), its practice cards (the
#: mock waits on it), or, on a bundle's own path, its practice cards where it has any and its
#: learn cards where it has none (resolved at each topic, so a group's own topics each read theirs).
_LEARN = "learn"
_PRACTICE = "practice"
_MOCK = "mock"
