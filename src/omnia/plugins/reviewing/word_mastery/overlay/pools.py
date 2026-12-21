"""Where a choice's wrong options come from, read once per review session (:class:`PoolSource`).

Reaches Anki only through :mod:`omnia.core.system.anki_compat`. A Level-1 choice offers other
notes' answers (the template's answer field, each with its note's group and distinct values); a
Level-2 choice offers other notes' items of the round's target (read by the target's own rules,
:class:`~omnia.core.language.notes.items.ItemReader`). Either is indexed into a
:class:`~..quiz.ScopedPool`, off the main thread when the panel warms up.
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from typing import Optional

from omnia.core.language.notes.items import ItemReader
from omnia.core.language.notes.text import strip_markup
from omnia.core.system import anki_compat
from omnia.plugins.reviewing.word_mastery.quiz import ScopedPool
from omnia.plugins.reviewing.word_mastery.stages.levels.level_two import AnswerTarget
from omnia.plugins.reviewing.word_mastery.stages.plan import ShowPlan
from omnia.plugins.reviewing.word_mastery.stages.template_spec import NoteTypeSetup

# What makes a field value more than plain text: markup, an entity, a media/AV tag, a cloze, or
# an invisible formatting character. A value with none of these is its own plain text.
_MARKUP = re.compile(r"[<&\[{­​-‍⁠﻿]")


@dataclass(frozen=True)
class PoolSource:
    """One note type's answers a choice draws wrong options from.

    Attributes:
        fields: Level 1: the answer, group and distinct field names.
        target: Level 2: the target whose items are drawn from (None at Level 1).
    """

    fields: tuple[str, str, str] = ("", "", "")
    target: Optional[AnswerTarget] = None

    @classmethod
    def of(cls, plan: ShowPlan) -> PoolSource:
        """The source of ``plan``'s choice."""
        round_ = plan.round
        if round_ is not None and round_.level == 2:
            target = next(
                (t for t in plan.spec.level_two.targets if t.id == round_.target), None
            )
            if target is not None:
                return cls(target=target)
        return cls(fields=plan.spec.pool_fields())

    @classmethod
    def every(cls, setup: NoteTypeSetup) -> set[PoolSource]:
        """Every source a note type's choices may draw from (to warm them all)."""
        found = set()
        for spec in setup.templates.values():
            if spec.asks:
                found.add(cls(fields=spec.pool_fields()))
            found |= {cls(target=target) for target in spec.level_two.targets}
        return found

    def read(self, note_type: str, reader: ItemReader) -> ScopedPool:
        """Read and index ``note_type``'s answers (any thread the collection allows)."""
        if self.target is not None:
            return ScopedPool(self._items(note_type, self.target, reader))
        return read_pool(note_type, self.fields)

    @staticmethod
    def _items(
        note_type: str, target: AnswerTarget, reader: ItemReader
    ) -> Iterator[tuple[str, str, str]]:
        rows = anki_compat.note_type_field_values(note_type, [target.field])
        for _nid, values in rows:
            for item in reader.items(
                values.get(target.field, "") or "", target.items, target.answer_part
            ):
                yield item.answer, "", ""


def _plain(value: str) -> str:
    """``value`` as one line of plain text; :func:`strip_markup` only when it has markup.

    Most answer fields are plain words, and the pool reads every note of a note type on the
    main thread: skipping the markup pass for them is most of the build time.
    """
    if _MARKUP.search(value):
        return strip_markup(value, keep_line_breaks=False)
    return " ".join(value.split())


def read_pool(note_type: str, fields: tuple[str, str, str]) -> ScopedPool:
    """Read and index ``note_type``'s answers with their group and distinct values.

    Any thread the collection allows. ``fields`` is ``(answer, group, distinct)``; an unnamed
    group or distinct field is not read and reads as empty.
    """
    answer, group, distinct = fields
    named = list(dict.fromkeys(name for name in fields if name))
    rows = anki_compat.note_type_field_values(note_type, named)

    def value(values: Mapping[str, str], name: str) -> str:
        return _plain(values.get(name, "")) if name else ""

    return ScopedPool(
        (value(values, answer), value(values, group), value(values, distinct))
        for _nid, values in rows
    )
