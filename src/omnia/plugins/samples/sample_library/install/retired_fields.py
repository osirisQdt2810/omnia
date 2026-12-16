"""Fields a later version of a sample renamed or removed, and what an update does about them.

A sample's manifest lists them (``field_renames``, ``field_removals``) so an update can carry
a note type made by an older version over to the current shape. The update works in three
steps, in this order, inside one undo step:

1. **carry**: a field that goes away hands its content to the field that replaces it, on
   every note where that field is empty or shows the same text (the leaving field only added
   markup) — so a note never loses what only the leaving field held;
2. **remove** the leaving fields;
3. **rename**: Anki cannot rename a field onto a name still in use, so this comes last.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

import html
import re
from collections.abc import Sequence
from dataclasses import dataclass

from omnia.plugins.samples.sample_library.install.note_type import same_name

_TAG_RE = re.compile(r"<[^>]*>")
_SPACE_RE = re.compile(r"\s+")


@dataclass(frozen=True)
class FieldRename:
    """A field a later version renamed (the manifest's ``field_renames``).

    A note type that still has ``old`` gets it renamed to ``new``, content and all. When it
    ALSO has a field called ``new``, that one is removed first, after handing its content to
    ``old`` where ``old`` is empty (see :class:`FieldCarry`).
    """

    old: str
    new: str


@dataclass(frozen=True)
class FieldRemoval:
    """A field a later version dropped (the manifest's ``field_removals``).

    ``into`` names the field that takes its content where that field is empty or shows the
    same text (see :class:`FieldCarry`); blank when nothing needs it.
    """

    field: str
    into: str = ""


@dataclass(frozen=True)
class FieldCarry:
    """Before ``source`` is removed, ``target`` takes its content on the notes that need it."""

    target: str
    source: str

    @staticmethod
    def takes(target_value: str, source_value: str) -> bool:
        """Whether a note's ``target`` takes the ``source`` value.

        Yes when ``source`` shows something and ``target`` shows nothing or the same text:
        ``target`` then loses nothing (an image counts as something).
        """
        if _blank(source_value) or target_value == source_value:
            return False
        return _blank(target_value) or _letters(target_value) == _letters(source_value)


@dataclass(frozen=True)
class RetiredFields:
    """Every field rename and removal of a sample, as the manifest lists them."""

    renames: tuple[FieldRename, ...] = ()
    removals: tuple[FieldRemoval, ...] = ()

    def names(self) -> tuple[str, ...]:
        """The names that go away: each rename's old name and each removed field."""
        return (*(r.old for r in self.renames), *(r.field for r in self.removals))

    def applies_to(self, fields: Sequence[str]) -> bool:
        """Whether a note type with ``fields`` still has a field that goes away."""
        return any(_match(name, fields) is not None for name in self.names())

    def resolve(self, fields: Sequence[str]) -> RetiredChanges:
        """What the update does to a note type with ``fields`` (names as it spells them)."""
        renames: list[FieldRename] = []
        removed: list[str] = []
        carries: list[FieldCarry] = []
        for rename in self.renames:
            old = _match(rename.old, fields)
            if old is None:
                continue
            taken = _match(rename.new, fields)
            if taken is not None and taken != old:
                removed.append(taken)
                carries.append(FieldCarry(old, taken))
            renames.append(FieldRename(old, rename.new))
        for removal in self.removals:
            gone = _match(removal.field, fields)
            if gone is None or gone in removed:
                continue
            removed.append(gone)
            into = _match(removal.into, fields) if removal.into else None
            if into is not None and into not in removed:
                carries.append(FieldCarry(into, gone))
        return RetiredChanges(tuple(renames), tuple(removed), tuple(carries))


@dataclass(frozen=True)
class RetiredChanges:
    """:meth:`RetiredFields.resolve` for one note type: renames, removals and carries."""

    renames: tuple[FieldRename, ...] = ()
    removed: tuple[str, ...] = ()
    carries: tuple[FieldCarry, ...] = ()


def _match(name: str, names: Sequence[str]) -> str | None:
    return next((n for n in names if same_name(n, name)), None)


def _text(value: str) -> str:
    """What a field shows as text: tags dropped, entities decoded, spaces collapsed."""
    text = html.unescape(_TAG_RE.sub(" ", value or "")).replace("\xa0", " ")
    return _SPACE_RE.sub(" ", text).strip()


def _letters(value: str) -> str:
    """The text without any spacing: markup may add or drop spaces (``<b>x</b> , y``)."""
    return _SPACE_RE.sub("", _text(value))


def _blank(value: str) -> bool:
    """Whether a field shows nothing (empty, or only markup and spaces, like ``<br>``)."""
    return not _text(value) and not re.search(r"<img\b", value or "", re.IGNORECASE)
