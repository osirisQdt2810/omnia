"""Which group of decks each topic tag names: :class:`TopicDeckMap`.

Pure: no ``aqt``/``anki`` import.

Nothing to set up: the map is read from the decks the learner already has, again on every
dry run. A topic's segment is matched to one group among its candidates (the groups at the
top first, then the groups inside the one its parent topic matched) by two signs:

- the NAME: how well the group's own name spells the segment (:class:`NameLikeness`), so
  ``classic-ds`` finds ``01 Data Structures (Classic)`` before any card is in it;
- the CARDS: how much the topic's cards and the cards already in the group are the same ones
  (their overlap over their union), so a group the learner renamed keeps its topic.

A pair counts when the name spells the whole segment or more than half of the cards are shared;
pairs are taken best first (the name breaks a tie), one group per segment and one segment per
group. A segment two groups like equally (two decks of one name) is ambiguous: its cards are
skipped, never guessed.
"""

from __future__ import annotations

from collections.abc import Collection, Iterable
from dataclasses import dataclass
from typing import Optional

from omnia.plugins.samples.sample.shared_features.study_path.decks.layout import (
    SEPARATOR,
    DeckLayout,
    parts,
)
from omnia.plugins.samples.sample.shared_features.study_path.decks.likeness import (
    NameLikeness,
)
from omnia.plugins.samples.sample.shared_features.study_path.topics import TopicPath

#: The share of cards in common that alone ties a topic to a group.
_CARDS_ALONE = 0.5
#: Scores this close are equal (a tie is ambiguous).
_DIGITS = 6

_Segments = tuple[str, ...]


@dataclass(frozen=True)
class TopicMatch:
    """Where a topic's cards belong.

    Attributes:
        group: The deepest group the topic names (None: none does).
        depth: How many of the topic's segments it matched (0: none).
        ambiguous: Two groups named one of its segments equally.
    """

    group: Optional[str] = None
    depth: int = 0
    ambiguous: bool = False


class TopicDeckMap:
    """Matches topics to groups, by their names and the cards already in them.

    Args:
        layout: Where the groups are.
        groups: Every group (:meth:`DeckLayout.groups`).
        cards: One ``(topic, home deck name)`` per card in play.
    """

    def __init__(
        self,
        layout: DeckLayout,
        groups: Collection[str],
        cards: Iterable[tuple[TopicPath, str]],
    ) -> None:
        self._layout = layout
        self._groups = groups
        self._likeness = NameLikeness()
        self._in_topic: dict[_Segments, set[int]] = {}
        self._in_group: dict[str, set[int]] = {}
        for index, (topic, home) in enumerate(cards):
            for cut in range(1, topic.depth + 1):
                self._in_topic.setdefault(topic.segments[:cut], set()).add(index)
            segments = parts(home)
            for cut in range(1, len(segments) + 1):
                group = SEPARATOR.join(segments[:cut])
                if group in groups:
                    self._in_group.setdefault(group, set()).add(index)
        self._children = self._child_groups()
        self._named: dict[_Segments, str] = {}
        self._ambiguous: set[_Segments] = set()
        self._resolve((), None)

    def find(self, topic: TopicPath) -> TopicMatch:
        """The deepest group the topic names, following its segments down."""
        found = TopicMatch()
        for cut in range(1, topic.depth + 1):
            key = topic.segments[:cut]
            if key in self._ambiguous:
                return TopicMatch(ambiguous=True)
            group = self._named.get(key)
            if group is None:
                break
            found = TopicMatch(group, cut)
        return found

    def _child_groups(self) -> dict[Optional[str], list[str]]:
        """The candidates under each group, and at the top (``None``): the tracks with a tracks
        deck, every group without one (a deck around the tracks does not matter)."""
        children: dict[Optional[str], list[str]] = {}
        for group in sorted(self._groups):
            segments = parts(group)
            above = (
                SEPARATOR.join(segments[:cut])
                for cut in range(len(segments) - 1, 0, -1)
            )
            parent = next((name for name in above if name in self._groups), None)
            if parent is not None:
                children.setdefault(parent, []).append(group)
            if not self._layout.tracks_deck or self._layout.is_track(group):
                children.setdefault(None, []).append(group)
        return children

    def _resolve(self, prefix: _Segments, parent: Optional[str]) -> None:
        """Match the segments under ``prefix`` to the groups under ``parent``, then go down."""
        candidates = self._children.get(parent, [])
        depth = len(prefix) + 1
        names = sorted(
            {k[-1] for k in self._in_topic if len(k) == depth and k[:-1] == prefix}
        )
        pairs = sorted(
            (
                (score, name, group)
                for name in names
                for group in candidates
                if (score := self._score((*prefix, name), group)) is not None
            ),
            key=lambda pair: (-pair[0][0], -pair[0][1], pair[1], pair[2]),
        )
        taken_names: set[str] = set()
        taken_groups: set[str] = set()
        for score, name, group in pairs:
            if name in taken_names or group in taken_groups:
                continue
            taken_names.add(name)
            key = (*prefix, name)
            if any(
                (other_score, other) == (score, name)
                and other_group != group
                and other_group not in taken_groups
                for other_score, other, other_group in pairs
            ):
                self._ambiguous.add(key)
                continue
            taken_groups.add(group)
            self._named[key] = group
            self._resolve(key, group)

    def _score(self, key: _Segments, group: str) -> Optional[tuple[float, float]]:
        """How strongly the topic ``key`` names ``group``: both signs together, then the name
        alone (a deck named for the topic beats one that only holds its cards); None: not.
        """
        name = self._likeness.score(key[-1], self._layout.name(group))
        mine = self._in_topic.get(key, set())
        theirs = self._in_group.get(group, set())
        union = len(mine | theirs)
        shared = len(mine & theirs) / union if union else 0.0
        if name <= 0 and shared <= _CARDS_ALONE:
            return None
        return round(name + shared, _DIGITS), round(name, _DIGITS)
