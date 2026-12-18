"""A choice between parts: the right part and three others (:class:`PartChoices`).

A choice of four whole answers of a thousand characters each asks nothing anyone can read. A
stepped answer asks part k as a choice between this note's part k and the part k of three other
notes, each shown by its first sentence (so a choice reads in a glance): notes of the same group
(the same Topic) first, then any note, then, when the collection has too few, this note's own
other parts (which one comes here?). With fewer than two others, there is no choice: the part is
asked as a cue instead.

The pick is deterministic for one showing (seeded by its card, review count and part), so a
redraw asks the same.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

import hashlib
import random
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Optional

from omnia.plugins.samples.sample.interview_speaking.step_through.answer.parts import (
    sentences,
)

#: How many options a choice shows, the right one included.
OPTIONS = 4
#: A choice needs at least this many wrong options.
MIN_WRONG = 2


@dataclass(frozen=True)
class PoolNote:
    """Another note's parts, as a choice draws its wrong options from them.

    Attributes:
        note_id: The note.
        group: Its group (Topic); ``""`` for none.
        parts: Its parts' texts, in order.
    """

    note_id: int
    group: str
    parts: tuple[str, ...]


@dataclass(frozen=True)
class Choice:
    """The options of one part's choice, and which is right.

    Attributes:
        options: Each option's first sentence, in the order shown.
        correct: Where the right one is.
    """

    options: tuple[str, ...]
    correct: int


def first_sentence(text: str) -> str:
    """What an option shows of a part: its first sentence."""
    found = sentences(text)
    return found[0] if found else text


class PartChoices:
    """Draws each part's wrong options from the other notes' parts.

    Args:
        pool: The other notes of the note type, with their parts.
    """

    def __init__(self, pool: Sequence[PoolNote]) -> None:
        self._pool = tuple(pool)

    def choice(
        self,
        *,
        note_id: int,
        group: str,
        index: int,
        parts: Sequence[str],
        seed: str,
    ) -> Optional[Choice]:
        """Part ``index``'s choice; None when too few other options exist."""
        right = first_sentence(parts[index])
        rng = random.Random(_seed(f"{seed}\x1f{index}"))
        wrong: list[str] = []
        for tier in self._tiers(note_id, group, index, parts):
            fresh = list(dict.fromkeys(o for o in tier if o and o != right))
            rng.shuffle(fresh)
            for option in fresh:
                if option not in wrong and len(wrong) < OPTIONS - 1:
                    wrong.append(option)
        if len(wrong) < MIN_WRONG:
            return None
        options = [right, *wrong]
        rng.shuffle(options)
        return Choice(tuple(options), options.index(right))

    def _tiers(
        self, note_id: int, group: str, index: int, parts: Sequence[str]
    ) -> list[list[str]]:
        """Where wrong options come from, best first."""
        others = [n for n in self._pool if n.note_id != note_id and n.parts]
        same = [n for n in others if group and n.group == group]
        return [
            [first_sentence(_part_at(n.parts, index)) for n in same],
            [first_sentence(_part_at(n.parts, index)) for n in others],
            [first_sentence(text) for k, text in enumerate(parts) if k != index],
        ]


def _part_at(parts: Sequence[str], index: int) -> str:
    """``parts[index]``, or the last part of a note with fewer."""
    return parts[min(index, len(parts) - 1)]


def _seed(text: str) -> int:
    return int.from_bytes(hashlib.sha256(text.encode("utf-8")).digest()[:8], "big")
