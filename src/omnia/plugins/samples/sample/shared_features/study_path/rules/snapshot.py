"""The collection as one sweep reads it: :class:`PathCard` per card, :class:`PathSnapshot` whole.

Pure: no ``aqt``/``anki`` import. The reader (``sweep.reader``) fills these from one SQL read
and two searches; the planner, the report and Organise decks all work from them.

Study Path keeps one short key in a card's custom data (ADR-026): ``omsp`` = :data:`LOCKED` while
it holds the card suspended, :data:`RELEASED` once it let it go (a released card is never locked
again). A suspended card with neither mark and no other Omnia hold is the learner's own.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Optional

from omnia.plugins.samples.sample.shared_features.study_path.rules.roles import Role
from omnia.plugins.samples.sample.shared_features.study_path.topics import TopicPath

#: Study Path's id: its sample feature's, its config section, the owner of its card holds.
OWNER = "study_path"
#: Study Path's custom-data key (ADR-026: at most 8 bytes).
MARK_KEY = "omsp"
#: The mark of a card Study Path holds suspended (its card hold, ADR-107).
LOCKED = "l"
#: The mark of a card Study Path released.
RELEASED = "u"

_SUSPENDED = -1
_BURIED = (-2, -3)
_NEW = 0
_REVIEW = 2


@dataclass(frozen=True)
class PathCard:
    """One card of a note type Study Path is on (or one it marked, outside them).

    Attributes:
        card_id: The card.
        note_id: Its note.
        note_type_id: Its note type.
        ord: Its card template's ord.
        role: Its role (none outside the note types Study Path is on).
        home_deck_id: Its own deck (its home deck while in a filtered deck).
        filtered: It sits in a filtered deck now.
        ctype: Anki's card type (0 new, 1 learning, 2 review, 3 relearning).
        queue: Anki's queue (-1 suspended, -2/-3 buried).
        reps: How many times it was answered.
        position: Its place in the new-card queue, for a new card.
        custom: Its custom data.
        topics: Its note's topics (the leaves).
        secure: Secure at its role's bar (a review card found by the bar's search).
        held_elsewhere: Another Omnia component holds it suspended.
        sort_text: Its note's sort field, as stored (the drawer names a note by it).
        template: Its card template's name (``Ask``, ``Order``…; ``""`` when unknown).
        due_today: In review or (re)learning and due by the end of today.
    """

    card_id: int
    note_id: int
    note_type_id: int = 0
    ord: int = 0
    role: Role = Role.NONE
    home_deck_id: int = 0
    filtered: bool = False
    ctype: int = _NEW
    queue: int = 0
    reps: int = 0
    position: Optional[int] = None
    custom: Mapping[str, Any] = field(default_factory=dict)
    topics: frozenset[TopicPath] = frozenset()
    secure: bool = False
    held_elsewhere: bool = False
    sort_text: str = ""
    template: str = ""
    due_today: bool = False

    @property
    def is_new(self) -> bool:
        """Never studied (Anki's new type)."""
        return self.ctype == _NEW

    @property
    def is_review(self) -> bool:
        """In review (not new, not in (re)learning)."""
        return self.ctype == _REVIEW

    @property
    def suspended(self) -> bool:
        """``queue == -1``."""
        return self.queue == _SUSPENDED

    @property
    def available(self) -> bool:
        """Neither suspended nor buried."""
        return not self.suspended and self.queue not in _BURIED

    @property
    def mark(self) -> Optional[str]:
        """Study Path's mark (:data:`LOCKED` / :data:`RELEASED`), or None."""
        value = self.custom.get(MARK_KEY)
        return value if value in (LOCKED, RELEASED) else None

    @property
    def set_aside_by_user(self) -> bool:
        """Suspended by the learner: no mark of ours and no other Omnia hold."""
        return self.suspended and self.mark is None and not self.held_elsewhere

    @property
    def never_seen(self) -> bool:
        """New, unmarked and not put aside by the learner: the only card a sweep may lock.

        Held suspended by another Omnia component (Memory Stages' chain) counts too: that
        suspension is not the learner's, so the card is adopted.
        """
        return (
            self.is_new
            and self.mark is None
            and (self.available or self.held_elsewhere)
        )

    @property
    def ours_to_unsuspend(self) -> bool:
        """Suspended by our lock alone: releasing it unsuspends it."""
        return self.mark == LOCKED and self.suspended and not self.held_elsewhere


@dataclass(frozen=True)
class PathSnapshot:
    """Everything one sweep reads, at one moment.

    Attributes:
        cards: Every card of the note types Study Path is on.
        strays: Cards carrying our mark outside them (a note type switched off, a role gone).
        decks: Every deck's full name, by id.
        filtered_decks: The ids of the filtered decks.
        presets: The options preset each deck holding a card here uses, by deck id.
        today: The collection's day number.
        fsrs: Whether the collection schedules with FSRS.
        review_days: The collection days with an answer on these note types (the last year).
        reviews_today: Answers on these note types today.
    """

    cards: tuple[PathCard, ...] = ()
    strays: tuple[PathCard, ...] = ()
    decks: Mapping[int, str] = field(default_factory=dict)
    filtered_decks: frozenset[int] = frozenset()
    presets: Mapping[int, str] = field(default_factory=dict)
    today: int = 0
    fsrs: bool = True
    review_days: frozenset[int] = frozenset()
    reviews_today: int = 0

    def notes(self) -> dict[int, tuple[PathCard, ...]]:
        """The cards by note, in card order."""
        by_note: dict[int, list[PathCard]] = {}
        for card in self.cards:
            by_note.setdefault(card.note_id, []).append(card)
        return {
            nid: tuple(sorted(cards, key=lambda c: c.ord))
            for nid, cards in by_note.items()
        }
