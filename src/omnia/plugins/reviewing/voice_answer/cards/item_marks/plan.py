"""The back each card template should have for "Hide" (:class:`MarkPlan`).

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING

from omnia.core.components.config.note_types import NoteTypeSettings
from omnia.core.language.notes.items import ItemSource
from omnia.core.language.notes.template_marks import TemplateMarks

if TYPE_CHECKING:
    from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings


class MarkPlan:
    """Which backs of a note type differ from what its settings ask for.

    A card with no item fields, or on which Voice Answer is off, is left as it is. The marks do
    not wait for "Hide": they show nothing by themselves, and it can then be ticked at any time.

    Args:
        scoped: Voice Answer's settings on each note type and card.
    """

    def __init__(self, scoped: NoteTypeSettings[VoiceAnswerSettings]) -> None:
        self._scoped = scoped

    def changed(
        self, note_type_id: str, templates: Iterable[tuple[str, str, str]]
    ) -> dict[str, str]:
        """``{template name: new back}`` of the ``(name, front, back)`` that need one."""
        backs = {}
        for name, front, back in templates:
            if not self._scoped.enabled_for(note_type_id, name):
                continue
            settings = self._scoped.for_note_type(note_type_id, name)
            # Both rounds' fields: a mark shows nothing by itself, so round 2 need not be on.
            # What hides with one does show in the other's Hide: only while round 2 is on.
            first = ItemSource.all_of(settings.done_items)
            second = ItemSource.all_of(settings.done2_items)
            fields = [source.field for source in (*first, *second)]
            if not fields:
                continue
            hide_with: dict[str, list[str]] = {}
            for source in (*first, *(second if settings.done2_enabled else ())):
                hide_with.setdefault(source.field, []).extend(source.hide_with)
            marked = TemplateMarks(back, front).marked(fields, hide_with)
            if marked != back:
                backs[name] = marked
        return backs
