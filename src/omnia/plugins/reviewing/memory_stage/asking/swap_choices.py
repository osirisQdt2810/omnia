"""Which pairs a card template's swap lists may hold, for the settings page's pickers (ADR-093).

Pure: no ``aqt``/``anki`` imports. The rules are the setup check's (:mod:`.setup_checks`), so the
page offers only what the check would let through:

* a pair's ``from`` (a group's own, or one linked to it) is a field its side of the template
  shows where a swap reaches it;
* its ``to`` is any other field, whatever kind of content it holds (text, audio, image): the
  check says when the two differ, and refuses it where the side uses the ``from`` field inside
  markup, so there only the fields of the same kind are offered.

A field's kind is read from a sample of the notes (:class:`~omnia.core.language.notes.FieldKind`);
one no note fills is never offered, since swapping to or from it changes nothing. With no notes
to read at all, every field of a side is offered: nothing tells their kinds apart yet. The answer
field is left out by the page itself, which knows the answer field being edited.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Optional

from omnia.core.language.notes.field_kind import FieldKind
from omnia.plugins.reviewing.memory_stage.rendering.rewrite import TemplateRewriter


@dataclass(frozen=True)
class SwapChoices:
    """The fields a note type's swap pickers offer.

    Attributes:
        fields: The note type's fields, in order.
        kinds: Each field's kind in the notes read; None for one no note fills.
        has_notes: Whether any note was read (without one, kinds are unknown).
    """

    fields: tuple[str, ...]
    kinds: Mapping[str, Optional[str]] = field(default_factory=dict)
    has_notes: bool = False

    @classmethod
    def of(
        cls, fields: Sequence[str], notes: Sequence[Mapping[str, str]]
    ) -> SwapChoices:
        """Read each field's kind off ``notes`` (field name -> stored value)."""
        kinds = {
            name: FieldKind.dominant(str(note.get(name, "") or "") for note in notes)
            for name in fields
        }
        return cls(tuple(fields), kinds, bool(notes))

    def front(self, source: str) -> dict[str, list[str]]:
        """``{from: [to, ...]}`` for a front template ``source``, in the note type's order."""
        shown = TemplateRewriter.shown_fields(source)
        in_markup = TemplateRewriter.markup_fields(source)
        return {
            name: self._others(name, same_kind=name in in_markup)
            for name in self.fields
            if name in shown and self._usable(name)
        }

    def back(self, source: str) -> dict[str, list[str]]:
        """``{from: [to, ...]}`` for a back template ``source``."""
        return self.front(source)

    def _usable(self, name: str) -> bool:
        return not self.has_notes or self.kinds.get(name) is not None

    def _others(self, source: str, *, same_kind: bool = False) -> list[str]:
        """Every other field a note fills (every other field while none was read); with
        ``same_kind``, only those holding what ``source`` holds (a kind not known passes).
        """
        kind = self.kinds.get(source)

        def fits(name: str) -> bool:
            other = self.kinds.get(name)
            return not (same_kind and kind and other and other != kind)

        return [
            name
            for name in self.fields
            if name != source and self._usable(name) and fits(name)
        ]
