"""What each topic's cards add up to: :class:`TopicTree` and its :class:`TopicTally` per topic.

Pure: no ``aqt``/``anki`` import.

Every card is counted once at its topic and once at every group above it, whatever how many of
the note's tags meet there: a card tagged ``a::b`` and ``a::c`` counts once at ``a``. One pass
over the cards, so a 40k-card collection is a few hundred thousand dict operations. Nothing
assumes a depth: a tree of ``track::section::technique`` tags is as deep as its tags are.

The tree only counts. Whether a topic is learned is the gate's to say
(:class:`~omnia.plugins.samples.sample.shared_features.study_path.rules.gate.PathGate`), against the
thresholds the learner set.
"""

from __future__ import annotations

import enum
from collections.abc import Iterable
from dataclasses import dataclass

from omnia.plugins.samples.sample.shared_features.study_path.topics.tags import (
    TopicPath,
)


class TopicStatus(enum.Enum):
    """Where a topic stands, as the map shows it (a word beside its colour, never colour alone)."""

    NEW = "new"  # nothing of it studied yet
    LEARNING = "learning"  # learn cards started, not enough secure
    LEARNED = "learned"  # enough learn cards secure: its practice opens
    PRACTICED = "practiced"  # enough practice cards secure too
    MOCK_READY = "mock_ready"  # practiced, with mock cards to take


@dataclass
class TopicTally:
    """One topic's card counts, by role (cards the learner set aside are not counted).

    Attributes:
        learn_total: Learn cards.
        learn_secure: Of those, secure at the learn bar.
        learn_started: Of those, studied at least once.
        practice_total: Practice cards.
        practice_secure: Of those, secure at the practice bar.
        practice_started: Of those, studied at least once.
        mock_total: Mock cards.
        mock_secure: Of those, secure at the practice bar.
    """

    learn_total: int = 0
    learn_secure: int = 0
    learn_started: int = 0
    practice_total: int = 0
    practice_secure: int = 0
    practice_started: int = 0
    mock_total: int = 0
    mock_secure: int = 0

    def count(self, role: str, *, secure: bool, started: bool) -> None:
        """Add one card of ``role`` (``learn`` / ``practice`` / ``mock``)."""
        if role == "learn":
            self.learn_total += 1
            self.learn_secure += secure
            self.learn_started += started
        elif role == "practice":
            self.practice_total += 1
            self.practice_secure += secure
            self.practice_started += started
        elif role == "mock":
            self.mock_total += 1
            self.mock_secure += secure


class TopicTree:
    """Every topic met, with its tallies; groups roll their children up."""

    def __init__(self) -> None:
        self._tallies: dict[TopicPath, TopicTally] = {}
        # Each node's children, built on first ask and dropped by the next add.
        self._kids: dict[TopicPath, list[TopicPath]] | None = None

    def add(
        self,
        topics: Iterable[TopicPath],
        role: str,
        *,
        secure: bool = False,
        started: bool = False,
    ) -> None:
        """Count one card of ``role`` tagged with ``topics``: once at each node they reach."""
        nodes = {node for topic in topics for node in topic.ancestors()}
        self._kids = None
        for node in nodes:
            tally = self._tallies.get(node)
            if tally is None:
                tally = self._tallies[node] = TopicTally()
            tally.count(role, secure=secure, started=started)

    def tally(self, topic: TopicPath) -> TopicTally:
        """``topic``'s tallies (all zero for a topic no card has)."""
        return self._tallies.get(topic) or TopicTally()

    def has(self, topic: TopicPath) -> bool:
        """Whether any card reaches ``topic``."""
        return topic in self._tallies

    def nodes(self) -> list[TopicPath]:
        """Every topic and group, sorted by path (a group just before what it holds)."""
        return sorted(self._tallies)

    def roots(self) -> list[TopicPath]:
        """The top-level topics."""
        return [node for node in self.nodes() if node.depth == 1]

    def children(self, topic: TopicPath) -> list[TopicPath]:
        """The topics one level under ``topic``, sorted (an index built once per tree)."""
        if self._kids is None:
            kids: dict[TopicPath, list[TopicPath]] = {}
            for node in self.nodes():
                parent = node.parent
                if parent is not None:
                    kids.setdefault(parent, []).append(node)
            self._kids = kids
        return list(self._kids.get(topic, ()))
