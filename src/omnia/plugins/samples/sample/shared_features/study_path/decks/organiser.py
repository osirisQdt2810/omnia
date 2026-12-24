"""The dry run of Organise decks: where each card would go (:class:`DeckOrganiser`).

Pure: no ``aqt``/``anki`` import.

For each card of a note type Study Path is on, with a role: its GROUP is the deepest group its
topic names (``topic::serving::rag::chunking`` -> ``Interview::01 Serving::02 RAG``; by name or
by the cards already there, see :class:`~.topic_map.TopicDeckMap`), else the group its own deck
sits in; its target is that group's stage deck of its role. A Mock card
whose topic names a whole track goes in the track's mock deck (``9 Track Mock``), one whose
topic names a section in the section's (``3 Mock``). Nothing assumes how deep the decks go.

A card on SEVERAL topics belongs to each of their groups as much as to any other, so it stays in
the group it sits in when that group holds one of its topics' groups (a section's Cross-topic
question, a track's mock tagged with techniques of several sections); else it goes by its first
topic, as a card on one topic does.

A PRACTICE card also gets its topic's sub-deck: the one its topic's lessons sit in below the
group's learn stage deck (:class:`~.subdecks.TopicSubdecks`), under the same name below the
practice stage deck (``…::1 Learn::03 Replication`` -> ``…::2 Interview::03 Replication``); a
practice card on several topics goes in :data:`CROSS_TOPIC` there instead. A topic whose lessons
keep no sub-deck leaves its practice in the stage deck itself. Mock cards stay one deck per group,
and a practice card kept in its group's mock deck is a mock interview's pushback: it stays beside
its mock.

A card already in its target (or a deck under it) is left alone. Skipped, each with its reason:
a card in a filtered deck (study that deck first), one with no group, one whose topic names two
groups equally. A target whose options preset differs from the card's deck is flagged:
desired retention, FSRS parameters and limits would change for it.

The plan's :attr:`MovePlan.fingerprint` is what the learner confirmed: the move re-plans inside
its op and refuses when the result differs (decks changed meanwhile).
"""

from __future__ import annotations

import hashlib
from collections.abc import Mapping
from dataclasses import dataclass, field

from omnia.plugins.samples.sample.shared_features.study_path.decks.layout import (
    SEPARATOR,
    DeckLayout,
)
from omnia.plugins.samples.sample.shared_features.study_path.decks.subdecks import (
    TopicSubdecks,
)
from omnia.plugins.samples.sample.shared_features.study_path.decks.topic_map import (
    TopicDeckMap,
)
from omnia.plugins.samples.sample.shared_features.study_path.rules import (
    PathCard,
    PathSnapshot,
    Role,
)

#: A skipped card's reason, as the plan counts it.
FILTERED = "filtered"
NO_TRACK = "no_track"
AMBIGUOUS = "ambiguous"
#: The preset a deck created for a stage starts with.
DEFAULT_PRESET = "Default"
#: The sub-deck of a practice stage deck that holds its practice on several topics.
CROSS_TOPIC = "99 Cross-topic"


@dataclass(frozen=True)
class CardPlacement:
    """One card's move.

    Attributes:
        card_id: The card.
        from_deck: Its deck now.
        to_deck: Its stage deck.
        preset_changes: The stage deck uses another options preset.
    """

    card_id: int
    from_deck: str
    to_deck: str
    preset_changes: bool = False


@dataclass(frozen=True)
class MovePlan:
    """What Organise decks would do.

    Attributes:
        moves: Each card's move.
        create: The stage decks that do not exist yet.
        skipped: How many cards were left, by reason.
    """

    moves: tuple[CardPlacement, ...] = ()
    create: tuple[str, ...] = ()
    skipped: Mapping[str, int] = field(default_factory=dict)

    @property
    def fingerprint(self) -> str:
        """The moves, as one hash (order-independent): what the learner confirmed."""
        pairs = sorted((move.card_id, move.to_deck) for move in self.moves)
        text = "\n".join(f"{cid}\t{deck}" for cid, deck in pairs)
        return hashlib.sha1(text.encode("utf-8"), usedforsecurity=False).hexdigest()

    def by_target(self) -> dict[str, list[int]]:
        """The card ids per stage deck."""
        found: dict[str, list[int]] = {}
        for move in self.moves:
            found.setdefault(move.to_deck, []).append(move.card_id)
        return found

    def payload(self) -> dict[str, object]:
        """The preview the drawer draws: moves grouped ``from -> to`` with counts."""
        groups: dict[tuple[str, str], list[bool]] = {}
        for move in self.moves:
            groups.setdefault((move.from_deck, move.to_deck), []).append(
                move.preset_changes
            )
        return {
            "fingerprint": self.fingerprint,
            "count": len(self.moves),
            "groups": [
                {
                    "from": source,
                    "to": target,
                    "count": len(flags),
                    "presetChanges": any(flags),
                }
                for (source, target), flags in sorted(groups.items())
            ],
            "create": list(self.create),
            "skipped": dict(self.skipped),
        }


class DeckOrganiser:
    """Plans Organise decks from a snapshot."""

    def __init__(self, layout: DeckLayout) -> None:
        self._layout = layout

    def plan(self, snapshot: PathSnapshot) -> MovePlan:
        """Where each card in play would go (see the module docstring)."""
        groups = self._layout.groups(snapshot.decks.values())
        in_play = [
            card
            for card in snapshot.cards
            if card.role is not Role.NONE and card.role in self._layout.stage_names
        ]
        topics = TopicDeckMap(
            self._layout,
            groups,
            (
                (min(card.topics), snapshot.decks.get(card.home_deck_id, ""))
                for card in in_play
                if card.topics
            ),
        )
        subdecks = TopicSubdecks(
            self._layout,
            (
                (card.topics, snapshot.decks.get(card.home_deck_id, ""))
                for card in in_play
                if card.role is Role.LEARN
            ),
        )
        ids_by_name = {name: deck_id for deck_id, name in snapshot.decks.items()}
        moves: list[CardPlacement] = []
        create: dict[str, None] = {}
        skipped: dict[str, int] = {}
        for card in in_play:
            if card.filtered:
                skipped[FILTERED] = skipped.get(FILTERED, 0) + 1
                continue
            home = snapshot.decks.get(card.home_deck_id, "")
            target, reason = self._target(card, home, groups, topics, subdecks)
            if target is None:
                skipped[reason] = skipped.get(reason, 0) + 1
                continue
            if home == target or home.startswith(target + SEPARATOR):
                continue
            if self._beside_its_mock(card, home, target):
                continue
            target_id = ids_by_name.get(target)
            if target_id is None:
                create[target] = None
            target_preset = (
                snapshot.presets.get(target_id, DEFAULT_PRESET)
                if target_id is not None
                else DEFAULT_PRESET
            )
            home_preset = snapshot.presets.get(card.home_deck_id, DEFAULT_PRESET)
            moves.append(
                CardPlacement(
                    card.card_id,
                    home,
                    target,
                    preset_changes=target_preset != home_preset,
                )
            )
        return MovePlan(tuple(moves), tuple(create), skipped)

    def _target(
        self,
        card: PathCard,
        home: str,
        groups: set[str],
        topics: TopicDeckMap,
        subdecks: TopicSubdecks,
    ) -> tuple[str | None, str]:
        """The card's stage deck (and, for practice, its topic's sub-deck), or None and why."""
        own = self._layout.place(home).group
        topic = min(card.topics) if card.topics else None
        group, whole = None, False
        if topic is not None:
            match = topics.find(topic)
            if own and self._stays(card, own, topics):
                group = own
                whole = self._layout.is_track(own, groups)
            elif match.ambiguous:
                return None, AMBIGUOUS
            elif match.group is not None:
                group = match.group
                # The topic names this group itself (nothing deeper): a track's own mock.
                whole = match.depth == topic.depth and self._layout.is_track(
                    match.group, groups
                )
        if group is None:
            group = own
        if not group:
            return None, NO_TRACK
        target = self._layout.target(group, card.role, track=whole)
        if card.role is not Role.PRACTICE or topic is None:
            return target, ""
        if len(card.topics) > 1:
            return f"{target}{SEPARATOR}{CROSS_TOPIC}", ""
        subdeck = subdecks.of(topic, group)
        return (f"{target}{SEPARATOR}{subdeck}" if subdeck else target), ""

    def _beside_its_mock(self, card: PathCard, home: str, target: str) -> bool:
        """A practice card in the mock deck of the group it belongs to: a mock's pushback."""
        place = self._layout.place(home)
        return (
            card.role is Role.PRACTICE
            and place.role is Role.MOCK
            and bool(place.group)
            and target.startswith(f"{place.group}{SEPARATOR}")
        )

    @staticmethod
    def _stays(card: PathCard, own: str, topics: TopicDeckMap) -> bool:
        """A card on several topics stays in ``own`` when ``own`` holds one of their groups."""
        if len(card.topics) < 2:
            return False
        inside = own + SEPARATOR
        found = (topics.find(topic) for topic in card.topics)
        return any(
            match.group is not None
            and (match.group == own or match.group.startswith(inside))
            for match in found
        )
