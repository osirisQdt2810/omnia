"""The scenes that lack something, and the write that gives it to them (:class:`OlderScenes`)."""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, ClassVar, Optional

from omnia.core.language.i18n import Text, tr
from omnia.core.language.notes.tables import FieldRows
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.movie_listening.scene.fields import NoteLines
from omnia.plugins.samples.sample.movie_listening.scene.writing import (
    QuestionWriter,
    SceneText,
)

IPA, QUIZ, TALK = "IPA", "Quiz", "Talk"
#: What Anki's Undo calls it.
UNDO = Text("Complete older scenes", "Bổ sung cảnh cũ")


@dataclass(frozen=True)
class OlderScene:
    """One scene that lacks something.

    Attributes:
        note_id: Its note.
        note_type: Its note type: who writes its questions is set there.
        film: Its film's name.
        text: Its lines, and where we are.
        lacks: The fields of :data:`IPA`, :data:`QUIZ` and :data:`TALK` it has empty.
    """

    note_id: int
    note_type: str
    film: str
    text: SceneText
    lacks: frozenset[str]

    @property
    def asks(self) -> bool:
        """Whether questions, or what a chat opens with, are to be written; a scene that says
        very little is never asked about."""
        return bool(self.lacks & {QUIZ, TALK}) and QuestionWriter.enough(self.text)


class OlderScenes:
    """Reads and completes the scenes of some note types.

    Args:
        note_types: Their names.
    """

    #: The only fields that are ever written.
    FIELDS: ClassVar[tuple[str, ...]] = (IPA, QUIZ, TALK)

    def __init__(self, note_types: Sequence[str]) -> None:
        self._note_types = tuple(note_types)

    def lacking(self, col: Any = None) -> list[OlderScene]:
        """The scenes that lack something, in the order they were added."""
        found = []
        for name in self._note_types:
            query = f'"note:{anki_compat.escape_search_term(name)}"'
            for note_id in anki_compat.find_note_ids(query, col):
                note = anki_compat.get_note_or_none(note_id, col)
                scene = self._scene(note, name) if note is not None else None
                if scene is not None:
                    found.append(scene)
        return found

    def _scene(self, note: Any, note_type: str) -> Optional[OlderScene]:
        fields = dict(note.items())
        lacks = self._empty(fields)
        lines = NoteLines.read(fields.get("Lines", ""))
        if not lacks or not lines:
            return None
        row = " ".join(FieldRows.read(fields.get("Scene", "")))
        _number, title, about, *_rest = [*(p.strip() for p in row.split("|")), "", ""]
        scene = OlderScene(
            int(note.id),
            note_type,
            " ".join(FieldRows.read(fields.get("Film", ""))),
            SceneText(tuple(lines), title, about),
            lacks,
        )
        return scene if IPA in lacks or scene.asks else None

    @classmethod
    def _empty(cls, fields: Mapping[str, str]) -> frozenset[str]:
        """Which of :attr:`FIELDS` the note has, and has empty (as Anki leaves them)."""
        return frozenset(
            name
            for name in cls.FIELDS
            if name in fields and not FieldRows.read(fields[name])
        )

    def write(self, col: Any, values: Mapping[int, Mapping[str, str]]) -> Any:
        """Fill the notes' empty fields with ``values``, as one undo step; return Anki's
        changes. A field the learner filled meanwhile keeps what they wrote."""
        step = col.add_custom_undo_entry(tr(UNDO))
        changed = []
        for note_id, written in values.items():
            note = anki_compat.get_note_or_none(note_id, col)
            if note is None:
                continue
            given = self._given(written, self._empty(dict(note.items())))
            for name, value in given.items():
                note[name] = value
            if given:
                changed.append(note)
        if changed:
            col.update_notes(changed)
        return anki_compat.merge_into_step(col, step)

    @staticmethod
    def _given(values: Mapping[str, str], empty: Collection[str]) -> dict[str, str]:
        return {
            name: value for name, value in values.items() if value and name in empty
        }
