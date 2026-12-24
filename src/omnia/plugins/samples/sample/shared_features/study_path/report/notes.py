"""Where each gated note stands, for another feature's view of it: :class:`NoteStates`.

Conversation View shows an interview conversation step by step; each step is a practice note
(or a mock). For each it asks the running Study Path where that note is: secure, open and being
studied, new, or held until its topics are learned (and which ones, how many more cards), and
which topics it is tagged with, each with the deck its lessons sit in. Built once per sweep with
the map, from what the map already counted, and kept until the next sweep.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping
from typing import Any

from omnia.plugins.samples.sample.shared_features.study_path.report.lanes import (
    ROLE_ORDER,
    NoteRole,
)
from omnia.plugins.samples.sample.shared_features.study_path.rules import (
    PathGate,
    PathSnapshot,
    Role,
)
from omnia.plugins.samples.sample.shared_features.study_path.topics import TopicPath


class NoteStates:
    """Each gated note's state, by note id (see the module docstring).

    Args:
        snapshot: The sweep's snapshot (the deck names).
        gate: The sweep's gate (why a note waits).
    """

    def __init__(self, snapshot: PathSnapshot, gate: PathGate) -> None:
        self._decks = snapshot.decks
        self._gate = gate

    def build(self, notes: Iterable[NoteRole]) -> dict[int, Mapping[str, Any]]:
        """``{note id: {state, locked, missing, topics}}`` for every gated note.

        ``state`` is ``secure``, ``locked``, ``studying`` or ``new``; ``missing`` lists each
        topic still in the way (``label``, ``needed``); ``topics`` each topic (``key``,
        ``label``, ``learnDeck``). A note practised and mocked is read by its practice cards.
        """
        found = list(notes)
        lessons = self._learn_decks(found)
        states: dict[int, Mapping[str, Any]] = {}
        for note in sorted(found, key=lambda n: ROLE_ORDER.index(n.role)):
            if note.role.gated and note.note_id not in states:
                states[note.note_id] = self._state(note, lessons)
        return states

    def _state(
        self, note: NoteRole, lessons: Mapping[TopicPath, str]
    ) -> Mapping[str, Any]:
        missing = (
            self._gate.verdict(note.topics, note.role).missing if note.locked else ()
        )
        return {
            "state": state_of(note),
            "locked": note.locked,
            "missing": [
                {"label": topic.label, "needed": self._gate.deficit(topic, note.role)}
                for topic in missing
            ],
            "topics": [
                {"key": t.key, "label": t.label, "learnDeck": lessons.get(t, "")}
                for t in sorted(note.topics)
            ],
        }

    def _learn_decks(self, notes: list[NoteRole]) -> dict[TopicPath, str]:
        """Per topic, the deck most of its single-topic lessons sit in."""
        counts: dict[TopicPath, Counter[str]] = {}
        for note in notes:
            if note.role is not Role.LEARN or len(note.topics) != 1:
                continue
            (topic,) = note.topics
            for card in note.cards:
                deck = self._decks.get(card.home_deck_id, "")
                if deck:
                    counts.setdefault(topic, Counter())[deck] += 1
        return {
            topic: min(found, key=lambda deck: (-found[deck], deck))
            for topic, found in counts.items()
        }


def state_of(note: NoteRole) -> str:
    """A note's state word: ``secure``, ``locked``, ``studying`` or ``new``."""
    if note.secure:
        return "secure"
    if note.locked:
        return "locked"
    return "studying" if note.started else "new"
