"""The collection's decks and note types, as the settings page's pickers offer them.

A deck or note type setting is stored by name. Typed by hand, a name that does not match fails
silently: the feature writes to a deck nobody looks at, or makes a note type nobody meant. The
page's picker offers the collection's own names instead, and this is where it gets them.

Read on the main thread when a panel opens (it is cheap), and handed to the pure payload builder,
so ``config_panel`` never touches the collection. Importing it touches nothing either: the
collection is reached only inside :meth:`CollectionChoices.read`.
"""

from __future__ import annotations

from dataclasses import dataclass

from omnia.core.logging import get_logger

logger = get_logger()


@dataclass(frozen=True)
class CollectionChoices:
    """The names a picker can offer, sorted as Anki sorts them in its own lists.

    Attributes:
        decks: Every deck's full name (``Parent::Child``).
        note_types: Every note type's name.
    """

    decks: tuple[str, ...] = ()
    note_types: tuple[str, ...] = ()

    @classmethod
    def read(cls) -> CollectionChoices:
        """The open collection's names, or none when it cannot be read.

        Never raises: a panel that cannot list the collection still opens, its pickers show the
        stored names (marked as not in the collection), and Save still works.
        """
        from omnia.core import anki_compat

        try:
            decks = [name for _deck_id, name in anki_compat.deck_names()]
            note_types = anki_compat.note_type_names()
        except Exception:
            logger.exception(
                "settings: could not read the collection's decks/note types"
            )
            return cls()
        return cls(decks=_sorted(decks), note_types=_sorted(note_types))

    def names_for(self, kind: str) -> tuple[str, ...]:
        """What a picker of ``kind`` (``"deck"`` or ``"note_type"``) offers; none for others."""
        return {"deck": self.decks, "note_type": self.note_types}.get(kind, ())


def _sorted(names: list[str]) -> tuple[str, ...]:
    return tuple(sorted(dict.fromkeys(str(name) for name in names), key=str.casefold))
