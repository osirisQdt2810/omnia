"""What the Assistant may read from the learner's collection: a narrow, read-only port.

:class:`CollectionView` is every collection read the Assistant makes, and nothing else: no
write, no review log beyond aggregate counts, no media. The snapshot builder works against it,
so its tests run on a stub with plain rows; :class:`~.anki_view.AnkiCollectionView` is the one
implementation over Anki, through ``anki_compat``, and runs on the collection thread.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Optional, Protocol


@dataclass(frozen=True)
class DeckRow:
    """One deck and what is due in it today (limits applied, subdecks included).

    Attributes:
        id: The deck's id.
        name: Its full name, ``Parent::Child``.
        new: New cards to study today.
        learning: Learning cards due today.
        review: Review cards due today.
        cards: Cards in the deck and its subdecks.
        filtered: A filtered deck.
    """

    id: int
    name: str
    new: int = 0
    learning: int = 0
    review: int = 0
    cards: int = 0
    filtered: bool = False

    @property
    def due(self) -> int:
        """Everything it offers today."""
        return self.new + self.learning + self.review

    @property
    def parent(self) -> str:
        """The parent deck's full name (``""`` at the top)."""
        return self.name.rpartition("::")[0]


@dataclass(frozen=True)
class DeckOptions:
    """The basics of a deck's options preset.

    Attributes:
        preset: The preset's name (``""`` for a filtered deck, which has none).
        new_per_day: New cards per day.
        reviews_per_day: Maximum reviews per day.
        learning_steps: In minutes.
        relearning_steps: In minutes.
        desired_retention: FSRS's desired retention, 0..1 (0 when not set).
        maximum_interval: In days.
        filtered: The deck is a filtered deck.
    """

    preset: str = ""
    new_per_day: int = 0
    reviews_per_day: int = 0
    learning_steps: tuple[float, ...] = ()
    relearning_steps: tuple[float, ...] = ()
    desired_retention: float = 0.0
    maximum_interval: int = 0
    filtered: bool = False


@dataclass(frozen=True)
class TemplateRow:
    """One card template: its name, and whether its front asks to type the answer."""

    name: str
    typing: bool = False


@dataclass(frozen=True)
class NoteTypeRow:
    """One note type: its fields, its card templates, and how many notes use it."""

    name: str
    fields: tuple[str, ...] = ()
    templates: tuple[TemplateRow, ...] = ()
    cloze: bool = False
    notes: int = 0

    @property
    def typing_templates(self) -> tuple[str, ...]:
        """The templates whose front asks to type the answer (``{{type:…}}``)."""
        return tuple(t.name for t in self.templates if t.typing)


@dataclass(frozen=True)
class CardRow:
    """The card under review: where it is and how it is scheduled (never its review log).

    Attributes:
        note_id: Its note (for its fields, read only when the learner allows card contents).
        deck_id: Its home deck.
        deck: Its home deck's full name.
        note_type: Its note type.
        template: The card template it comes from.
        state: ``new``, ``learning``, ``review`` or ``relearning``.
        interval_days: Its current interval.
        reviews: How many times it has been answered (an aggregate count).
        lapses: How many times it was forgotten (an aggregate count).
    """

    note_id: int
    deck_id: int
    deck: str
    note_type: str
    template: str
    state: str
    interval_days: int = 0
    reviews: int = 0
    lapses: int = 0


@dataclass(frozen=True)
class TemplateText:
    """One card template's source: what its front and back show (ADR-069).

    Attributes:
        name: The template's name ("Card 1", "mean2word").
        ord: Its place in the note type (0 for the first).
        front: The front template (``qfmt``), as written.
        back: The back template (``afmt``), as written.
    """

    name: str
    ord: int
    front: str = ""
    back: str = ""


@dataclass(frozen=True)
class NoteTypeTemplates:
    """One note type's card templates, its styling and its field names (the template index
    reads these; a renamed field is a changed note type)."""

    name: str
    templates: tuple[TemplateText, ...] = ()
    css: str = ""
    fields: tuple[str, ...] = ()


@dataclass(frozen=True)
class NoteRow:
    """One note's fields, read for the note index (only with "Include card contents").

    Attributes:
        id: The note's id.
        note_type: Its note type's name.
        mod: When it was last changed (seconds), so an unchanged note is not read again.
        fields: Its fields by name, as stored (markup included).
    """

    id: int
    note_type: str
    mod: int
    fields: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class CollectionNames:
    """Every deck and note type name: read first and cheaply, to tell what a question names."""

    decks: tuple[str, ...] = ()
    note_types: tuple[str, ...] = field(default_factory=tuple)


class CollectionView(Protocol):
    """Every read the Assistant makes of the collection (read-only; see the module docstring)."""

    def names(self) -> CollectionNames:
        """Every deck and note type name."""
        ...

    def decks(self) -> Sequence[DeckRow]:
        """Every deck with today's counts, parents first."""
        ...

    def note_types(self) -> Sequence[NoteTypeRow]:
        """Every note type."""
        ...

    def deck_options(self, deck_id: int) -> Optional[DeckOptions]:
        """The basics of ``deck_id``'s preset, or None when it cannot be read."""
        ...

    def card_states(self, deck_ids: Sequence[int]) -> Mapping[str, int]:
        """How many cards of those decks are new, learning, review, suspended…"""
        ...

    def deck_note_types(self, deck_ids: Sequence[int]) -> Sequence[str]:
        """The note types of the cards in those decks, the most used first."""
        ...

    def fsrs(self) -> bool:
        """Whether the collection schedules with FSRS."""
        ...

    def selected_deck_id(self) -> Optional[int]:
        """The deck selected in the deck list."""
        ...

    def current_card(self) -> Optional[CardRow]:
        """The card under review, or None when Anki is not reviewing."""
        ...

    def note_fields(self, note_id: int) -> Mapping[str, str]:
        """One note's fields, by name (as stored: markup included)."""
        ...

    def example_note(
        self, note_type: str, deck_id: Optional[int]
    ) -> Optional[Mapping[str, str]]:
        """The fields of one note of ``note_type`` (in ``deck_id`` when given), or None."""
        ...

    def note_type_templates(self) -> Sequence[NoteTypeTemplates]:
        """Every note type's card templates and styling."""
        ...

    def note_stamps(self, limit: int) -> Sequence[tuple[int, int]]:
        """``(note id, modified)`` of the ``limit`` notes changed last, newest first."""
        ...

    def note_rows(self, note_ids: Sequence[int]) -> Sequence[NoteRow]:
        """Those notes' fields (a note that is gone is left out)."""
        ...
