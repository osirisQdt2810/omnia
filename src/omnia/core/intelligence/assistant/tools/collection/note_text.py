"""A note as the agent's tools show it: its id, its fields as words, its tags, each card's
schedule.

One passage per note (kind ``note``, cited like the notes of ADR-069's index, so its chip opens
what was read and offers Browse). Its text opens with ``Note <id>``, so the model can read the
id back to call ``get_note``. The fields are read as plain words — markup, sounds and pictures
out — through :class:`~...knowledge.retrieval.collection_passages.CollectionPassages`, which also withholds a field that
reads as an instruction. Each card then gets one line of its schedule (ADR-070)::

    Card "word2mean" (deck "English"): review, due in 3 days, interval 12 days, stability
    15.2 days, recall 91%, ease 2.50, 9 reviews, 1 lapse

The card lines are composed FIRST and never cut: a caller that gives ``budget`` (the size its
passage is later shown at, e.g. ``get_note``'s ``cut=1800``) gets the fields trimmed into
whatever room is left, rather than long fields silently pushing every card's schedule past the
cut (``get_note`` exists to answer "how is this card doing?"). :attr:`MAX_CARDS` bounds a note
with many cards (cloze, Image Occlusion) the same way, whatever ``budget`` is.

A name is quoted (:func:`~...collection.snapshot.quoted`), so a deck or template name that reads
as an instruction is withheld too.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

from dataclasses import replace
from typing import ClassVar, Optional

from omnia.core.intelligence.assistant.collection.snapshot import quoted
from omnia.core.intelligence.assistant.collection.view import (
    CardSchedule,
    NoteDetail,
    NoteRow,
)
from omnia.core.intelligence.assistant.knowledge.passage import Passage
from omnia.core.intelligence.assistant.knowledge.retrieval.collection_passages import (
    CollectionPassages,
)


class NoteText:
    """Writes a :class:`NoteDetail` as a passage (see the module docstring).

    Args:
        field_chars: The most of each field kept.
        max_fields: The most fields kept (the first ones, in the note type's order).
        budget: The size the passage is shown at downstream (a tool's ``cite(cut=…)``); 0
            leaves the fields uncut here (the caller's own cut may still apply, with no
            guarantee the cards survive it). Set to reserve their room first.
    """

    #: The most tags repeated.
    MAX_TAGS: ClassVar[int] = 8
    #: The most cards whose schedule is said; the rest are only counted (a cloze or Image
    #: Occlusion note can carry dozens).
    MAX_CARDS: ClassVar[int] = 8

    def __init__(
        self, *, field_chars: int = 300, max_fields: int = 8, budget: int = 0
    ) -> None:
        self._field_chars = field_chars
        self._max_fields = max_fields
        self._budget = budget

    def passage(self, note: NoteDetail) -> Optional[Passage]:
        """``note`` as a passage (None when none of its fields holds a word)."""
        fields = dict(list(note.fields.items())[: self._max_fields])
        writer = CollectionPassages(field_chars=self._field_chars)
        base = writer.note(NoteRow(note.id, note.note_type, 0, fields))
        if base is None:
            return None
        # The id in plain text, so the model can read it back to get_note (its source title
        # alone is not enough: the block's title is also its chip's label, read far less
        # reliably than the body).
        head = [f"Note {note.id}", base.text]
        if note.tags:
            tags = ", ".join(quoted(tag, 40) for tag in note.tags[: self.MAX_TAGS])
            head.append(f"Tags: {tags}")
        cards = [self.card_line(card) for card in note.cards[: self.MAX_CARDS]]
        if len(note.cards) > self.MAX_CARDS:
            cards.append(f"(and {len(note.cards) - self.MAX_CARDS} more cards)")
        head_text = "\n".join(head)
        if self._budget:
            room = max(0, self._budget - len("\n".join(cards)) - 1)
            head_text = head_text[:room]
        return replace(base, text="\n".join([head_text, *cards]))

    @staticmethod
    def card_line(card: CardSchedule) -> str:
        """One card's schedule, in one line (see the module docstring)."""
        facts = [card.state]
        if card.suspended:
            facts.append("suspended")
        if card.buried:
            facts.append("buried")
        if card.due_in_days is not None:
            days = card.due_in_days
            facts.append(
                "due today"
                if days == 0
                else f"due in {days} days" if days > 0 else f"overdue by {-days} days"
            )
        if card.state != "new":
            facts.append(f"interval {card.interval_days} days")
        if card.stability_days:
            facts.append(f"stability {card.stability_days:.1f} days")
        recall = card.recall
        if recall is not None:
            facts.append(f"recall {recall:.0%}")
        if card.ease:
            facts.append(f"ease {card.ease:.2f}")
        facts.append(f"{card.reps} review{'' if card.reps == 1 else 's'}")
        facts.append(f"{card.lapses} lapse{'' if card.lapses == 1 else 's'}")
        return f"Card {quoted(card.template)} (deck {quoted(card.deck)}): " + ", ".join(
            facts
        )
