"""The Assistant's read port over a real Anki collection, through ``anki_compat``.

Every method is a short read-only query. It runs on Anki's collection thread: the Assistant's
answer worker asks for it with ``anki_compat.query_collection_and_wait`` and waits, so the Qt main
thread never runs a query (``gui/assistant/session.py``).

No ``aqt``/``anki`` at import: ``anki_compat`` imports them lazily.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, Optional

from omnia.core.assistant.collection.collection_view import (
    CardRow,
    CardSchedule,
    CollectionNames,
    DeckOptions,
    DeckRow,
    NoteDetail,
    NoteRow,
    NoteTypeRow,
    NoteTypeTemplates,
    TemplateRow,
    TemplateText,
)
from omnia.core.system import anki_compat

#: A card's ``type``, as a word.
_CARD_STATES = {0: "new", 1: "learning", 2: "review", 3: "relearning"}


class AnkiCollectionView:
    """:class:`~.collection_view.CollectionView` over Anki's collection ``col``."""

    def __init__(self, col: Any) -> None:
        self._col = col

    def names(self) -> CollectionNames:
        """Every deck and note type name."""
        return CollectionNames(
            decks=tuple(name for _id, name in anki_compat.deck_names(self._col)),
            note_types=tuple(anki_compat.note_type_names(self._col)),
        )

    def decks(self) -> Sequence[DeckRow]:
        """Every deck with today's counts, parents first."""
        return [DeckRow(**row) for row in anki_compat.deck_tree_rows(self._col)]

    def note_types(self) -> Sequence[NoteTypeRow]:
        """Every note type."""
        return [
            NoteTypeRow(
                name=row["name"],
                fields=tuple(row["fields"]),
                templates=tuple(
                    TemplateRow(n, typing) for n, typing in row["templates"]
                ),
                cloze=row["cloze"],
                notes=row["notes"],
            )
            for row in anki_compat.note_type_rows(self._col)
        ]

    def deck_options(self, deck_id: int) -> Optional[DeckOptions]:
        """The basics of ``deck_id``'s preset."""
        basics = anki_compat.deck_option_basics(deck_id, self._col)
        if basics.get("filtered"):
            return DeckOptions(filtered=True)
        return DeckOptions(
            preset=basics["preset"],
            new_per_day=basics["new_per_day"],
            reviews_per_day=basics["reviews_per_day"],
            learning_steps=tuple(basics["learning_steps"]),
            relearning_steps=tuple(basics["relearning_steps"]),
            desired_retention=basics["desired_retention"],
            maximum_interval=basics["maximum_interval"],
        )

    def card_states(self, deck_ids: Sequence[int]) -> Mapping[str, int]:
        """Aggregate counts per card state."""
        return anki_compat.card_state_counts(deck_ids, self._col)

    def deck_note_types(self, deck_ids: Sequence[int]) -> Sequence[str]:
        """The note types used in those decks, the most used first."""
        return anki_compat.deck_note_type_names(deck_ids, self._col)

    def fsrs(self) -> bool:
        """Whether FSRS is on."""
        return anki_compat.fsrs_enabled(self._col)

    def selected_deck_id(self) -> Optional[int]:
        """The deck selected in the deck list."""
        return anki_compat.selected_deck_id(self._col)

    def current_card(self) -> Optional[CardRow]:
        """The card under review, or None."""
        if not anki_compat.reviewing():
            return None
        card = anki_compat.current_card()
        if card is None:
            return None
        deck_id = int(anki_compat.effective_deck_id(card) or 0)
        return CardRow(
            note_id=int(card.nid),
            deck_id=deck_id,
            deck=anki_compat.deck_name(deck_id, self._col),
            note_type=anki_compat.card_note_type_name(card),
            template=anki_compat.card_template_name(card),
            state=_CARD_STATES.get(int(card.type), "new"),
            interval_days=max(0, int(card.ivl)),
            reviews=int(card.reps),
            lapses=int(card.lapses),
        )

    def note_fields(self, note_id: int) -> Mapping[str, str]:
        """One note's fields (``{}`` when it is gone)."""
        note = anki_compat.get_note_or_none(note_id, self._col)
        return {} if note is None else {str(k): str(v) for k, v in note.items()}

    def example_note(
        self, note_type: str, deck_id: Optional[int]
    ) -> Optional[Mapping[str, str]]:
        """One note of ``note_type`` (in ``deck_id`` when given)."""
        note = anki_compat.random_note_of_type(note_type, deck_id, self._col)
        return None if note is None else {str(k): str(v) for k, v in note.items()}

    def note_type_templates(self) -> Sequence[NoteTypeTemplates]:
        """Every note type's templates and styling."""
        return [
            NoteTypeTemplates(
                name=row["name"],
                templates=tuple(
                    TemplateText(t["name"], t["ord"], t["front"], t["back"])
                    for t in row["templates"]
                ),
                css=row["css"],
                fields=tuple(row.get("fields", ())),
            )
            for row in anki_compat.note_type_templates(self._col)
        ]

    def note_stamps(self, limit: int) -> Sequence[tuple[int, int]]:
        """The notes changed last, newest first."""
        return anki_compat.note_stamps(limit, self._col)

    def note_rows(self, note_ids: Sequence[int]) -> Sequence[NoteRow]:
        """Those notes' fields."""
        return [
            NoteRow(**row) for row in anki_compat.note_field_rows(note_ids, self._col)
        ]

    def find_notes(self, query: str, limit: int) -> tuple[tuple[int, ...], int]:
        """The first ``limit`` notes ``query`` finds, and how many in all."""
        try:
            found = anki_compat.find_note_ids(query, self._col)
        except Exception as exc:
            # Anki's SearchError (its message says what it could not read) goes back to the
            # model as ValueError; anything else is a real failure and propagates.
            if type(exc).__name__ != "SearchError":
                raise
            raise ValueError(str(exc)) from exc
        return tuple(found[: max(0, limit)]), len(found)

    def note_details(self, note_ids: Sequence[int]) -> Sequence[NoteDetail]:
        """Those notes, with their tags and their cards' schedules."""
        details = []
        for note_id in note_ids:
            note = anki_compat.get_note_or_none(note_id, self._col)
            if note is None:
                continue
            details.append(
                NoteDetail(
                    id=int(note_id),
                    note_type=anki_compat.note_note_type_name(note),
                    fields={str(k): str(v) for k, v in note.items()},
                    tags=tuple(str(tag) for tag in getattr(note, "tags", ()) or ()),
                    cards=tuple(
                        CardSchedule(**{k: v for k, v in row.items() if k != "id"})
                        for row in anki_compat.note_card_schedules(note_id, self._col)
                    ),
                )
            )
        return details

    def review_retention(self, deck_ids: Sequence[int], days: int) -> tuple[int, int]:
        """``(passed, answered)`` review answers over the last ``days``."""
        return anki_compat.review_pass_counts(deck_ids, days, self._col)
