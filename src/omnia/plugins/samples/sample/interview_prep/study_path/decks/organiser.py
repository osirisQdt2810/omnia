"""The dry run of Organise decks: where each card would go (:class:`DeckOrganiser`).

Pure: no ``aqt``/``anki`` import.

For each card of a note type Study Path is on, with a role: its GROUP is the deepest group its
topic names (``topic::serving::rag::chunking`` -> ``Interview::01 Serving::02 RAG``; by name or
by the cards already there, see :class:`~.topic_map.TopicDeckMap`), else the group its own deck
sits in; its target is that group's stage deck of its role. A Mock card
whose topic names a whole track goes in the track's mock deck (``9 Track Mock``), one whose
topic names a section in the section's (``3 Mock``). Nothing assumes how deep the decks go.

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

from omnia.plugins.samples.sample.interview_prep.study_path.decks.layout import (
    SEPARATOR,
    DeckLayout,
)
from omnia.plugins.samples.sample.interview_prep.study_path.decks.topic_map import (
    TopicDeckMap,
)
from omnia.plugins.samples.sample.interview_prep.study_path.rules import (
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
        ids_by_name = {name: deck_id for deck_id, name in snapshot.decks.items()}
        moves: list[CardPlacement] = []
        create: dict[str, None] = {}
        skipped: dict[str, int] = {}
        for card in in_play:
            if card.filtered:
                skipped[FILTERED] = skipped.get(FILTERED, 0) + 1
                continue
            home = snapshot.decks.get(card.home_deck_id, "")
            target, reason = self._target(card, home, groups, topics)
            if target is None:
                skipped[reason] = skipped.get(reason, 0) + 1
                continue
            if home == target or home.startswith(target + SEPARATOR):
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
        self, card: PathCard, home: str, groups: set[str], topics: TopicDeckMap
    ) -> tuple[str | None, str]:
        """The card's stage deck, or None and why."""
        topic = min(card.topics) if card.topics else None
        if topic is not None:
            match = topics.find(topic)
            if match.ambiguous:
                return None, AMBIGUOUS
            if match.group is not None:
                # The topic names this group itself (nothing deeper): a track's own mock.
                whole = match.depth == topic.depth
                track = whole and self._layout.is_track(match.group, groups)
                return self._layout.target(match.group, card.role, track=track), ""
        own = self._layout.place(home).group
        if own:
            return self._layout.target(own, card.role), ""
        return None, NO_TRACK
