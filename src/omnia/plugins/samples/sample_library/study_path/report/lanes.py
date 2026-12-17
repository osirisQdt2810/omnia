"""The map's decks view, as deep as the decks go: :class:`DeckLanes`.

Pure: no ``aqt``/``anki`` import.

Each group of decks (a track, a section of it, deeper still) is a card: a ring of how much of
everything under it is secure, a lane learn -> practice -> mock for the notes whose stage decks
sit right in it, and the cards of the groups under it, nested::

    01 Serving                 ring 64 %      lane: 9 Track Mock
        02 RAG                 ring 71 %      lane: 1 Learn > 2 Interview > 3 Mock
        03 Batching            ring 40 %      lane: 1 Learn > 2 Interview

A note's group is where its own deck sits (``DeckPlace.group``); notes in no group are drawn
last, as "Cards outside a track".
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from omnia.plugins.samples.sample_library.study_path.decks import (
    SEPARATOR,
    DeckLayout,
)
from omnia.plugins.samples.sample_library.study_path.rules import PathCard, Role
from omnia.plugins.samples.sample_library.study_path.topics import TopicPath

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
        statuses: Each topic's status, for the chips.
    """

    def __init__(self, layout: DeckLayout, statuses: Mapping[TopicPath, str]) -> None:
        self._layout = layout
        self._statuses = statuses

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
        return {
            "path": group,
            "name": self._layout.name(group),
            "progress": share(secure, total),
            "secure": secure,
            "total": total,
            "stages": self._lane(members),
            "groups": children,
        }

    def _lane(self, members: list[NoteRole]) -> list[dict[str, Any]]:
        """One stage per stage deck the notes sit in, learn -> practice -> mock."""
        stages: dict[tuple[Role, str], list[NoteRole]] = {}
        for note in members:
            label = note.stage or self._layout.stage_names.get(note.role, "")
            stages.setdefault((note.role, label), []).append(note)
        order = {role: index for index, role in enumerate(ROLE_ORDER)}
        return [
            self._stage(role, label, stages[(role, label)])
            for role, label in sorted(stages, key=lambda k: (order.get(k[0], 9), k[1]))
        ]

    def _stage(self, role: Role, label: str, notes: list[NoteRole]) -> dict[str, Any]:
        cards = [c for n in notes for c in n.cards]
        topics: dict[TopicPath, list[PathCard]] = {}
        for note in notes:
            for topic in note.topics:
                topics.setdefault(topic, []).extend(note.cards)
        secure = sum(c.secure for c in cards)
        return {
            "role": role.value,
            "label": label,
            "notes": len(notes),
            "open": sum(not n.locked for n in notes),
            "waiting": sum(n.locked for n in notes),
            "secure": secure,
            "total": len(cards),
            "share": share(secure, len(cards)),
            "topics": [
                {
                    "key": topic.key,
                    "label": topic.label,
                    "status": self._statuses.get(topic, "new"),
                    "share": share(sum(c.secure for c in group), len(group)),
                }
                for topic, group in sorted(topics.items())
            ],
        }
