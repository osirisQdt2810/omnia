"""Which pairs a card template's swap lists may hold, for the settings page's pickers (ADR-093).

Pure: no ``aqt``/``anki`` imports. The rules are the setup check's (:mod:`.setup_checks`), so the
page offers only what the check would let through:

* a front pair's ``from`` is a field the template's front shows where a swap reaches it; its
  ``to`` is another field holding the same kind of content (text, audio, image);
* a back pair's ``from`` is an audio field the template's back shows; its ``to`` is another
  audio field.

A field's kind is read from a sample of the notes (:class:`~omnia.core.language.notes.FieldKind`);
one no note fills is never offered, since swapping to or from it changes nothing. With no notes
to read at all, every field of a side is offered: nothing tells their kinds apart yet. The answer
field is left out by the page itself, which knows the answer field being edited.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Optional

from omnia.core.language.notes.field_kind import KIND_AUDIO, FieldKind
from omnia.plugins.reviewing.word_mastery.rendering.rewrite import TemplateRewriter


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
        return {
            name: self._like(name, self.kinds.get(name))
            for name in self.fields
            if name in shown and self._usable(name)
        }

    def back(self, source: str) -> dict[str, list[str]]:
        """``{from: [to, ...]}`` for a back template ``source``: audio fields only."""
        shown = TemplateRewriter.shown_fields(source)
        return {
            name: self._like(name, KIND_AUDIO)
            for name in self.fields
            if name in shown and self._is(name, KIND_AUDIO)
        }

    def _usable(self, name: str) -> bool:
        return not self.has_notes or self.kinds.get(name) is not None

    def _is(self, name: str, kind: str) -> bool:
        return not self.has_notes or self.kinds.get(name) == kind

    def _like(self, source: str, kind: Optional[str]) -> list[str]:
        """The other fields of ``kind`` (every other field while kinds are unknown)."""
        return [
            name
            for name in self.fields
            if name != source and (not self.has_notes or self.kinds.get(name) == kind)
        ]
