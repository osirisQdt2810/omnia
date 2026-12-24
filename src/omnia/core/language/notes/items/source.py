"""One field whose items count, read by its rules (:class:`ItemSource`).

Pure: no ``aqt``/``anki`` imports. Stored as Memory Stages' Level-2 target keys are::

    field = "Synonyms"
    items = {mode = "auto"}           # or {mode = "regex", pattern} / {mode = "python", code}
    answer_part = {mode = "auto"}

A setting that lists several (Voice Answer's fields whose any item moves a card on) stores a
list of these tables. Read leniently (ADR-010, ADR-024): a rule that cannot be read is Auto,
and an entry that names no field is skipped.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Optional

from omnia.core.language.notes.items.reader import Item, ItemReader
from omnia.core.language.notes.items.rule import ExtractionRule


@dataclass(frozen=True)
class ItemSource:
    """One field whose items count, read by its rules: ``{field, items, answer_part}``, and
    ``hide_with`` when something hides with it.

    Attributes:
        field: The note field's name.
        items: How the field is split into items.
        answer_part: How each item's answer part is picked.
        hide_with: The blocks of the card template that hide together with the field
            (``core/language/notes/template_marks.TemplateBlock`` keys).
    """

    field: str
    items: ExtractionRule = dataclasses.field(default_factory=ExtractionRule)
    answer_part: ExtractionRule = dataclasses.field(default_factory=ExtractionRule)
    hide_with: tuple[str, ...] = ()

    # ``Any``: a stored value read from the synced config, of whatever shape it was written.
    @classmethod
    def of(cls, stored: Any) -> Optional[ItemSource]:
        """Read one stored table; None for one that is not a table or names no field."""
        if not isinstance(stored, Mapping):
            return None
        name = stored.get("field")
        name = name.strip() if isinstance(name, str) else ""
        if not name:
            return None
        blocks = stored.get("hide_with")
        return cls(
            field=name,
            items=ExtractionRule.of(stored.get("items")),
            answer_part=ExtractionRule.of(stored.get("answer_part")),
            hide_with=tuple(
                key
                for key in (blocks if isinstance(blocks, (list, tuple)) else ())
                if isinstance(key, str)
            ),
        )

    @classmethod
    def all_of(cls, stored: Any) -> tuple[ItemSource, ...]:
        """The readable sources of a stored list (``()`` for anything but a list)."""
        if not isinstance(stored, Sequence) or isinstance(stored, str):
            return ()
        return tuple(source for source in (cls.of(entry) for entry in stored) if source)

    def stored(self) -> dict[str, Any]:
        """The source as a stored table."""
        table = {
            "field": self.field,
            "items": self.items.stored(),
            "answer_part": self.answer_part.stored(),
        }
        # Named only when there is some, so a table without any stays as it was written.
        return {**table, "hide_with": list(self.hide_with)} if self.hide_with else table

    def read(self, reader: ItemReader, fields: Mapping[str, str]) -> tuple[Item, ...]:
        """The items a note's fields hold in this source's field (none: the field is blank)."""
        return reader.of_note(fields, self.field, self.items, self.answer_part)
