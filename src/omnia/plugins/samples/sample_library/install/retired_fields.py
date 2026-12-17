"""Fields a later version of a sample renamed or removed, and what an update does about them.

A sample's manifest lists them (``field_renames``, ``field_removals``) so an update can carry
a note type made by an older version over to the current shape. The update works in three
steps, in this order, inside one undo step:

1. **carry**: a field that goes away hands its content to the field that replaces it, on
   every note where that field is empty or shows the same text (the leaving field only added
   markup) — so a note never loses what only the leaving field held. An ``html5_audio``
   removal (ADR-102) carries differently: its successor holds the note's audio, which becomes
   an HTML5 ``<audio>`` element (:class:`AudioCarry`), rebuilt from the leaving filename field
   when the audio field is empty — or from ITSELF when it already holds nothing but an
   orphaned ``omnia-…`` filename (a version before every audio row embedded its own clip wrote
   that bare, unplayable);
2. **remove** the leaving fields;
3. **rename**: Anki cannot rename a field onto a name still in use, so this comes last.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

import html
import re
from collections.abc import Sequence
from dataclasses import dataclass

from omnia.core.language.notes import AudioTag
from omnia.plugins.samples.sample_library.install.note_type import same_name

#: The one declared way a removed field's content is carried other than by copying it: the
#: field it goes into holds audio, written as an HTML5 ``<audio>`` element (ADR-102).
CARRY_HTML5_AUDIO = "html5_audio"
CARRY_KINDS = ("", CARRY_HTML5_AUDIO)

_TAG_RE = re.compile(r"<[^>]*>")
_SPACE_RE = re.compile(r"\s+")
#: A field holding nothing but a bare ``omnia-…`` media name — no ``[sound:]``, no ``<audio>``,
#: no wrapper at all. ``FieldKind``'s own bare-filename pattern assumes a name with no spaces,
#: but Smart Notes' own filenames embed the target field's display name verbatim
#: (``omnia-{nid}-Example 2 (audio).mp3``), spaces and all — so this one allows them, and is
#: narrowed to OUR prefix instead so it never mistakes a learner's own short note for a filename.
_STRAY_AUDIO_RE = re.compile(
    r"^omnia-[^<>\[\]]+\.(?:mp3|wav|m4a|ogg|oga|opus|webm)$", re.IGNORECASE
)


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
    same text (see :class:`FieldCarry`); blank when nothing needs it. ``carry`` is how:
    blank copies it, ``html5_audio`` makes ``into`` an ``<audio>`` element (:class:`AudioCarry`).
    """

    field: str
    into: str = ""
    carry: str = ""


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

    def carried(self, target_value: str, source_value: str) -> str | None:
        """``target``'s new value on a note, or None to leave it as it is."""
        return source_value if self.takes(target_value, source_value) else None


@dataclass(frozen=True)
class AudioCarry(FieldCarry):
    """Before the filename field ``source`` goes, the audio field ``target`` becomes HTML5.

    ``[sound:x]`` in ``target`` becomes ``<audio src="x">`` (text beside it stays); an empty
    ``target`` with a file name in ``source`` gets that file's element; a ``target`` that is
    ITSELF nothing but a bare ``omnia-…`` filename — a version before every audio row embedded
    its own clip (ADR-102) could write that, unplayable as it stands — becomes that same file's
    element too; anything else (already converted, both empty, or the learner's own text) is
    left alone, so running it again changes nothing.
    """

    def carried(self, target_value: str, source_value: str) -> str | None:
        """``target``'s new value on a note, or None to leave it as it is."""
        converted = AudioTag.from_sound_tags(target_value or "")
        if not AudioTag.sources(converted):
            stray = _text(converted)
            orphaned = _STRAY_AUDIO_RE.match(stray)
            if _blank(converted) or orphaned:
                name = stray if orphaned else _text(source_value)
                converted = AudioTag.html5(name) if name else target_value
        return converted if converted != (target_value or "") else None


@dataclass(frozen=True)
class RetiredFields:
    """Every field rename and removal of a sample, as the manifest lists them."""

    renames: tuple[FieldRename, ...] = ()
    removals: tuple[FieldRemoval, ...] = ()

    def names(self) -> tuple[str, ...]:
        """The names that go away: each rename's old name and each removed field."""
        return (*(r.old for r in self.renames), *(r.field for r in self.removals))

    def successors(self) -> dict[str, str]:
        """``{leaving name: the field that now holds its content}``, for settings that name it.

        Each rename, and each ``html5_audio`` removal (its audio field plays what the filename
        field named). A plain removal has no successor: its content may have gone nowhere.
        """
        found = {r.old: r.new for r in self.renames}
        found.update(
            {r.field: r.into for r in self.removals if r.carry == CARRY_HTML5_AUDIO}
        )
        return found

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
                kind = AudioCarry if removal.carry == CARRY_HTML5_AUDIO else FieldCarry
                carries.append(kind(into, gone))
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
