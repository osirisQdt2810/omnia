"""The map's decks view, as deep as the decks go: :class:`DeckLanes`.

Pure: no ``aqt``/``anki`` import.

The decks view answers WHERE to study (the topics view answers what you know). Each group of
decks (a track, a section of it, deeper still) is a card: how many of the cards under it are
due today, new and open, or locked, a lane learn -> practice -> mock of the stage decks right in
it, each with the same three counts, and the cards of the groups under it, nested::

    01 Networking              3 due · 5 new · 12 locked      lane: 9 Track Mock
        02 Naming              2 due · 4 new · 6 locked       lane: 1 Learn > 2 Interview > 3 Mock
        03 Routing             1 due · 1 new · 6 locked       lane: 1 Learn > 2 Interview

A note's group is where its own deck sits (``DeckPlace.group``); notes in no group are drawn
last, as "Cards outside a track". A card the learner suspended counts nowhere.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from omnia.plugins.samples.sample.shared_features.study_path.decks import (
    SEPARATOR,
    DeckLayout,
)
from omnia.plugins.samples.sample.shared_features.study_path.rules import PathCard, Role
from omnia.plugins.samples.sample.shared_features.study_path.topics import TopicPath

#: The roles in teaching order, as the lanes run.
ROLE_ORDER = (Role.LEARN, Role.PRACTICE, Role.MOCK)


@dataclass(frozen=True)
class NoteRole:
    """One note's cards of one role, as the map counts them.

    Attributes:
        group: The deck group its first card's deck sits in (``""``: none).
        stage: That deck's stage name as written (``"9 Track Mock"``), ``""`` for none.
    """

    note_id: int
    role: Role
    cards: tuple[PathCard, ...]
    locked: bool
    secure: bool
    started: bool
    position: float
    text: str
    topics: frozenset[TopicPath]
    group: str
    stage: str = ""


def share(secure: int, total: int) -> float:
    """``secure / total`` rounded for the page (0 for nothing)."""
    return round(secure / total, 4) if total else 0.0


class DeckLanes:
    """Builds the decks view: nested group cards, each with its own lane.

    Args:
        layout: The groups and stage decks.
    """

    def __init__(self, layout: DeckLayout) -> None:
        self._layout = layout

    def build(
        self, notes: list[NoteRole], deck_groups: Iterable[str]
    ) -> list[dict[str, Any]]:
        """The top-level group cards (each holding its own), then the cards in no group."""
        own: dict[str, list[NoteRole]] = {}
        for note in notes:
            own.setdefault(note.group, []).append(note)
        known = set(deck_groups) | {group for group in own if group}
        kids: dict[str, set[str]] = {}
        for group in own:
            node = group
            while node:
                up = self._parent(node, known)
                if node in kids.get(up, set()):
                    break
                kids.setdefault(up, set()).add(node)
                node = up
        cards = [
            self._card(group, own, kids) for group in self._sorted(kids.get("", ()))
        ]
        if own.get(""):
            cards.append(self._card("", own, {}))
        return cards

    @staticmethod
    def _parent(group: str, known: set[str]) -> str:
        """The nearest group above ``group`` (``""``: it is a top-level one)."""
        segments = group.split(SEPARATOR)
        for cut in range(len(segments) - 1, 0, -1):
            candidate = SEPARATOR.join(segments[:cut])
            if candidate in known:
                return candidate
        return ""

    @staticmethod
    def _sorted(groups: Iterable[str]) -> list[str]:
        return sorted(groups, key=str.casefold)

    def _card(
        self,
        group: str,
        own: Mapping[str, list[NoteRole]],
        kids: Mapping[str, set[str]],
    ) -> dict[str, Any]:
        children = [
            self._card(kid, own, kids) for kid in self._sorted(kids.get(group, ()))
        ]
        members = own.get(group, [])
        cards = [c for n in members for c in n.cards]
        secure = sum(c.secure for c in cards) + sum(k["secure"] for k in children)
        total = len(cards) + sum(k["total"] for k in children)
        counts = _counts(members)
        return {
            "path": group,
            "name": self._layout.name(group),
            "progress": share(secure, total),
            "secure": secure,
            "total": total,
            **{key: counts[key] + sum(k[key] for k in children) for key in counts},
            "stages": self._lane(group, members),
            "groups": children,
        }

    def _lane(self, group: str, members: list[NoteRole]) -> list[dict[str, Any]]:
        """One stage per stage deck the notes sit in, learn -> practice -> mock."""
        stages: dict[tuple[Role, str], list[NoteRole]] = {}
        for note in members:
            label = note.stage or self._layout.stage_names.get(note.role, "")
            stages.setdefault((note.role, label), []).append(note)
        order = {role: index for index, role in enumerate(ROLE_ORDER)}
        return [
            self._stage(group, role, label, stages[(role, label)])
            for role, label in sorted(stages, key=lambda k: (order.get(k[0], 9), k[1]))
        ]

    @staticmethod
    def _stage(
        group: str, role: Role, label: str, notes: list[NoteRole]
    ) -> dict[str, Any]:
        cards = [c for n in notes for c in n.cards]
        secure = sum(c.secure for c in cards)
        return {
            "role": role.value,
            "label": label,
            "deck": SEPARATOR.join(part for part in (group, label) if part),
            "notes": len(notes),
            "open": sum(not n.locked for n in notes),
            "waiting": sum(n.locked for n in notes),
            "secure": secure,
            "total": len(cards),
            "share": share(secure, len(cards)),
            **_counts(notes),
        }


def _counts(notes: Iterable[NoteRole]) -> dict[str, int]:
    """``{"due", "new", "locked"}``: the cards due today, the new ones open to study, and the
    ones Study Path holds (every card of a locked note)."""
    due = new = locked = 0
    for note in notes:
        for card in note.cards:
            if note.locked:
                locked += 1
            elif card.available and card.due_today:
                due += 1
            elif card.available and card.is_new:
                new += 1
    return {"due": due, "new": new, "locked": locked}
