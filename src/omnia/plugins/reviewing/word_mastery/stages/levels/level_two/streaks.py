"""Each target's ladder, kept in the card's custom data (:class:`LadderRecord`).

Pure: no ``aqt``/``anki`` imports. Anki allows an add-on's custom data on a card at most 100
bytes, shared with every other user of it (Memory Stages' lock mark, a deck's own scheduling
code), so the ladders take one short value under :data:`LADDER_KEY`: three characters per
target, its id, its rung digit and its streak as a letter (``j`` is 0, ``k`` one right, ``i``
one miss): ``"a2jb1k"`` is target ``a`` at the cue with no streak, ``b`` at the choice, one
right. Five targets take 15 characters; a value that does not read is no ladder at all.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

from omnia.plugins.reviewing.word_mastery.stages.levels.level_two.ladder import (
    Rung,
    TargetState,
)

#: The custom-data key (at most 8 bytes, as Anki requires).
LADDER_KEY = "omwv"
_ZERO = ord("j")
_LIMIT = 9
_ENTRY = re.compile(r"([a-z])([0-3])([a-s])")


class LadderRecord:
    """Reads and writes the ladders of one card's custom data."""

    @staticmethod
    def read(custom_data: Mapping[str, Any]) -> dict[str, TargetState]:
        """Each target's state, by id (none for an unreadable value)."""
        value = custom_data.get(LADDER_KEY)
        if not isinstance(value, str):
            return {}
        return {
            key: TargetState(Rung(int(rung)), ord(streak) - _ZERO)
            for key, rung, streak in _ENTRY.findall(value)
        }

    @staticmethod
    def encode(states: Mapping[str, TargetState]) -> str:
        """``states`` as the stored value, by id."""
        parts = []
        for key in sorted(states):
            state = states[key]
            streak = max(-_LIMIT, min(_LIMIT, state.streak))
            parts.append(f"{key}{int(state.rung)}{chr(_ZERO + streak)}")
        return "".join(parts)

    @classmethod
    def with_state(
        cls, custom_data: Mapping[str, Any], target: str, state: TargetState
    ) -> str:
        """The stored value with ``target``'s state replaced, the others kept."""
        states = cls.read(custom_data)
        states[target] = state
        return cls.encode(states)
