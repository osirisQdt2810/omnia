"""The learner's card templates and notes as passages the Assistant finds and cites (ADR-069).

* **A template** is one passage per side: a card template's front, its back, and the note
  type's styling. Cited ``Note type › Card › Front``; its key is the note type, so a question
  naming the note type (or one of its card templates) gets that note type's templates first.
* **A note** is one passage: its note type, then each field as ``Field: words``. Fields are read
  as plain words (markup, sounds and pictures out, never a file), each cut to
  :attr:`CollectionPassages.FIELD_CHARS`.

Templates and notes are the learner's data, and may have come from anyone (a shared deck): a
template or a field that reads as an instruction to a model is withheld, as the collection
facts withhold such a name (:data:`~...collection.snapshot.WITHHELD`).

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import ClassVar, Optional

from omnia.core.intelligence.assistant.collection.snapshot import WITHHELD, field_text
from omnia.core.intelligence.assistant.collection.view import NoteRow, NoteTypeTemplates
from omnia.core.intelligence.assistant.guard.injection import InjectionDetector
from omnia.core.intelligence.assistant.knowledge.passage import Passage, SourceRef


class CollectionPassages:
    """Writes templates and notes as passages (see the module docstring).

    Args:
        detector: Spots text that reads as an instruction to a model.
        field_chars: The most of each field a note's passage keeps (:attr:`FIELD_CHARS` by
            default).
    """

    FIELD_CHARS: ClassVar[int] = 300
    #: The longest template side kept (a template is markup; its first part says the most).
    TEMPLATE_CHARS: ClassVar[int] = 3000
    #: A side's title, by its part.
    SIDES: ClassVar[tuple[str, str]] = ("Front", "Back")

    def __init__(
        self,
        detector: Optional[InjectionDetector] = None,
        *,
        field_chars: Optional[int] = None,
    ) -> None:
        self._detector = detector or InjectionDetector()
        self._field_chars = field_chars or self.FIELD_CHARS

    def templates(self, note_types: Sequence[NoteTypeTemplates]) -> list[Passage]:
        """Every side of every card template, and each note type's styling."""
        found: list[Passage] = []
        for note_type in note_types:
            for template in note_type.templates:
                for part, (side, text) in enumerate(
                    zip(self.SIDES, (template.front, template.back), strict=True)
                ):
                    found += self._template(
                        note_type.name,
                        template.ord,
                        part,
                        f"{template.name} › {side}",
                        text,
                    )
            found += self._template(
                note_type.name, len(note_type.templates), 0, "Styling", note_type.css
            )
        return found

    def note(self, row: NoteRow) -> Optional[Passage]:
        """One note as a passage (None when none of its fields holds a word)."""
        lines = []
        for name, value in row.fields.items():
            words = field_text(value)[: self._field_chars]
            if not words:
                continue
            if self._detector.detect(words):
                words = WITHHELD
            lines.append(f"{name}: {words}")
        if not lines:
            return None
        first = lines[0].split(": ", 1)[1][:40]
        return Passage(
            id=f"note:{row.id}",
            ref=SourceRef(
                kind="note",
                key=row.note_type,
                path=str(row.id),
                section=0,
                title=first,
                doc_title=row.note_type,
            ),
            language="",
            text=f"Note type: {row.note_type}\n" + "\n".join(lines),
        )

    def _template(
        self, note_type: str, ord_: int, part: int, title: str, text: str
    ) -> list[Passage]:
        source = str(text or "").strip()[: self.TEMPLATE_CHARS]
        if not source:
            return []
        if self._detector.detect(source):
            source = WITHHELD
        return [
            Passage(
                id=f"template:{note_type}#{ord_}.{part}",
                ref=SourceRef(
                    kind="template",
                    key=note_type,
                    path=note_type,
                    section=ord_,
                    title=title,
                    doc_title=note_type,
                ),
                language="",
                text=source,
                part=part,
            )
        ]
