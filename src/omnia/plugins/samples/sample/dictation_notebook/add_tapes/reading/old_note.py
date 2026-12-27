"""A note told apart by what its fields hold (:class:`OldNoteReader`). Pure.

Decks of listening questions name their fields as they like, so nothing goes by name but the
number: the sound is the field with a sound in it, the picture the one with a picture, the script
the lettered lines without Vietnamese signs and the translation those with them.
"""

from __future__ import annotations

import html
import re
import unicodedata
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import ClassVar, Optional

from omnia.plugins.samples.sample.dictation_notebook.add_tapes.reading.rows import (
    LetteredRows,
)


@dataclass(frozen=True)
class OldLine:
    """One line of the script, and its translation (``""``: none)."""

    letter: str
    text: str
    vi: str = ""


@dataclass(frozen=True)
class OldTape:
    """What one old note gives a tape.

    Attributes:
        note_id: The old note, which is only ever read.
        name: How it calls itself ("Set 9 Test 02: 1"), or ``""``.
        sound: The sound's file name.
        photo: The picture's file name, or ``""``.
        answer: The letter of the line that fits, or ``""``.
        lines: The lines, from A on.
    """

    note_id: int
    name: str
    sound: str
    photo: str = ""
    answer: str = ""
    lines: tuple[OldLine, ...] = field(default=())

    _NUMBER: ClassVar[re.Pattern[str]] = re.compile(r"\d+")

    @property
    def slug(self) -> str:
        """The new note's ID: the name with numbers of two digits, so that they sort."""
        plain = unicodedata.normalize("NFKD", self.name).encode("ascii", "ignore")
        words = re.findall(r"[a-z]+|\d+", plain.decode().lower())
        return "-".join(w.zfill(2) if w.isdigit() else w for w in words) or (
            f"note-{self.note_id}"
        )

    @property
    def label(self) -> str:
        """What stands on the cassette: "T2 · Q1" for a test's question, or the last number."""
        test = re.search(r"\btest\s*0*(\d+)\D+0*(\d+)\s*$", self.name, re.I)
        if test:
            return f"T{test[1]} · Q{test[2]}"
        numbers = self._NUMBER.findall(self.name)
        return f"Tape {int(numbers[-1])}" if numbers else ""


class OldNoteReader:
    """Reads the fields of one note."""

    _SOUND: ClassVar[re.Pattern[str]] = re.compile(
        r"\[sound:([^\]]+)\]|<audio[^>]*?\bsrc=[\"']([^\"']+)[\"']", re.I
    )
    _PHOTO: ClassVar[re.Pattern[str]] = re.compile(
        r"<img[^>]*?\bsrc=[\"']([^\"']+)[\"']", re.I
    )
    _TAG: ClassVar[re.Pattern[str]] = re.compile(r"<[^>]*>")
    #: The names a note's number goes by.
    _NAMES: ClassVar[tuple[str, ...]] = ("no", "id", "number", "name", "title")

    def read(self, note_id: int, fields: Mapping[str, str]) -> Optional[OldTape]:
        """The tape in ``fields``, or None: no sound, or no lettered lines in English."""
        sound = self._first(self._SOUND, fields)
        scripts = [rows for rows in map(LetteredRows.read, fields.values()) if rows]
        english = next((s for s in scripts if not self._vietnamese(s)), None)
        if not sound or english is None:
            return None
        other = next((s for s in scripts if self._vietnamese(s)), {})
        lines = tuple(
            OldLine(at, said, other.get(at, "")) for at, said in english.items()
        )
        return OldTape(
            note_id,
            self._name(fields),
            sound,
            self._first(self._PHOTO, fields),
            self._answer(fields, english),
            lines,
        )

    @staticmethod
    def _first(pattern: re.Pattern[str], fields: Mapping[str, str]) -> str:
        for value in fields.values():
            found = pattern.search(value)
            if found:
                return html.unescape(next(g for g in found.groups() if g))
        return ""

    @staticmethod
    def _vietnamese(script: Mapping[str, str]) -> bool:
        """Whether most of its lines have a sign English does not."""
        marked = [
            any(ord(c) > 127 for c in line if c.isalpha()) for line in script.values()
        ]
        return sum(marked) * 2 > len(marked)

    @classmethod
    def _plain(cls, value: str) -> str:
        return " ".join(html.unescape(cls._TAG.sub(" ", value)).split())

    @classmethod
    def _name(cls, fields: Mapping[str, str]) -> str:
        by_name = {name.strip().lower(): value for name, value in fields.items()}
        for name in cls._NAMES:
            text = cls._plain(by_name.get(name, ""))
            if text and len(text) <= 60:
                return text
        return ""

    @classmethod
    def _answer(cls, fields: Mapping[str, str], script: Mapping[str, str]) -> str:
        """The field that is one letter of the script and nothing else."""
        for value in fields.values():
            letter = cls._plain(value).strip("().").upper()
            if letter in script:
                return letter
        return ""
