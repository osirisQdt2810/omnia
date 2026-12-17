"""The collection's decks, note types and fields, as the settings page's pickers offer them.

A deck or note type setting is stored by name. Typed by hand, a name that does not match fails
silently: the feature writes to a deck nobody looks at, or makes a note type nobody meant. The
page's picker offers the collection's own names instead, and this is where it gets them.

Read on the main thread when a panel opens (it is cheap), and handed to the pure payload builder,
so the form never touches the collection. Importing it touches nothing either: the
collection is reached only inside :meth:`CollectionChoices.read`.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

from omnia.core.components.logs import get_logger

logger = get_logger()

#: Anki's deck path separator.
DECK_SEPARATOR = "::"


@dataclass(frozen=True)
class CollectionChoices:
    """The names a picker can offer, sorted as Anki sorts them in its own lists.

    Attributes:
        decks: Every deck's full name (``Parent::Child``).
        note_types: Every note type's name.
        fields_by_note_type: Each note type's field names, in the note type's own order (the
            order a field picker offers them in).
        templates_by_note_type: Each note type's card template names, in its own order (what
            a per-card map offers to tick).
    """

    decks: tuple[str, ...] = ()
    note_types: tuple[str, ...] = ()
    fields_by_note_type: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    templates_by_note_type: Mapping[str, tuple[str, ...]] = field(default_factory=dict)

    @classmethod
    def read(cls) -> CollectionChoices:
        """The open collection's names, or none when it cannot be read.

        Never raises: a panel that cannot list the collection still opens, its pickers show the
        stored names (marked as not in the collection), and Save still works.
        """
        from omnia.core.system import anki_compat

        try:
            decks = [name for _deck_id, name in anki_compat.deck_names()]
            note_types = _sorted(anki_compat.note_type_names())
            fields = {
                name: tuple(anki_compat.note_type_field_names(name))
                for name in note_types
            }
            templates = {
                name: tuple(anki_compat.note_type_template_names(name))
                for name in note_types
            }
        except Exception:
            logger.exception(
                "settings: could not read the collection's decks/note types"
            )
            return cls()
        return cls(
            decks=_sorted(decks),
            note_types=note_types,
            fields_by_note_type=fields,
            templates_by_note_type=templates,
        )

    @property
    def subdecks(self) -> tuple[str, ...]:
        """The own names of the collection's sub-decks (``A::B::1 Learn`` -> ``1 Learn``),
        once each, sorted: what a ``subdeck`` picker offers."""
        return _sorted(
            [
                name.rsplit(DECK_SEPARATOR, 1)[1]
                for name in self.decks
                if DECK_SEPARATOR in name
            ]
        )

    def names_for(self, kind: str) -> tuple[str, ...]:
        """What a picker of ``kind`` (``"deck"``, ``"subdeck"`` or ``"note_type"``) offers; none
        for others."""
        if kind == "subdeck":
            return self.subdecks
        return {"deck": self.decks, "note_type": self.note_types}.get(kind, ())

    def fields_of(self, note_type: str) -> tuple[str, ...]:
        """``note_type``'s field names; none for a note type this collection does not have."""
        return tuple(self.fields_by_note_type.get(note_type, ()))

    def all_fields(self) -> tuple[str, ...]:
        """Every note type's field names, once each, sorted: what a feature's own page offers
        for a field setting every note type reads until one has its own."""
        return _sorted(
            [name for fields in self.fields_by_note_type.values() for name in fields]
        )

    def templates_of(self, note_type: str) -> tuple[str, ...]:
        """``note_type``'s card template names; none for one this collection does not have."""
        return tuple(self.templates_by_note_type.get(note_type, ()))


def _sorted(names: list[str]) -> tuple[str, ...]:
    return tuple(sorted(dict.fromkeys(str(name) for name in names), key=str.casefold))
