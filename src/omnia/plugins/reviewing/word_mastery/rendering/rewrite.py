"""An in-memory copy of a card template, with fields swapped and a typing box added (ADR-091).

Pure: no ``aqt``/``anki`` imports. The stored note type is never written: the renderer
(:mod:`.renderer`) hands the rewritten copy to Anki's card-layout renderer for one showing.

* :class:`FieldSwap` — which field stands in for which on one showing: a swap group's pair and
  its linked pairs, each one way or both ways (every pair replaced at once, so ``A ↔ B`` puts
  each in the other's place). A group stored before linked pairs also takes the companions of
  its pair (``Definition (audio)`` for ``Definition``), to the same companion of the other.
* :class:`TemplateRewriter` — the rewrite itself, tag by tag: ``{{Field}}`` with any filters,
  and the ``{{#Field}}``/``{{^Field}}``/``{{/Field}}`` sections that test it. A use through
  ``type:`` or ``cloze:`` is left alone: that box or deletion asks for the field itself.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from omnia.core.language.notes.field_kind import KIND_AUDIO, KIND_TEXT
from omnia.plugins.reviewing.word_mastery.stages.template_spec import (
    IMPLIED_AUDIO,
)
from omnia.plugins.reviewing.word_mastery.stages.template_spec import (
    SwapPair as SwapGroup,
)

#: The filter that hides the answer in a swapped-in text field; answered by the renderer's
#: ``field_filter`` hook, during the renders it makes, and by nothing else.
MASK_FILTER = "omnia_mask"
#: A Level-2 round's back: the field becomes the asked item's clip (``[sound:…]``, or nothing).
CLIP_FILTER = "omnia_clip"
#: A Level-2 round's back: the field becomes the line naming the asked item.
ITEM_FILTER = "omnia_item"
_TAG = re.compile(r"\{\{([^{}]+?)\}\}")
_SECTION_MARKS = "#^/"
#: A ``<script>`` or ``<style>`` element, and an HTML tag (its attributes): a field used inside
#: any of them is markup, not content (:meth:`TemplateRewriter.markup_fields`).
_SCRIPT = re.compile(r"<(script|style)\b.*?</\1\s*>", re.S | re.I)
_HTML_TAG = re.compile(r"<[A-Za-z][^<>]*>")
#: Uses that ask for the field itself (a typing box, a cloze deletion): never swapped.
_FIXED = frozenset({"type", "cloze"})


@dataclass(frozen=True)
class FieldSwap:
    """Fields that stand in for other fields on one showing.

    Attributes:
        pairs: ``(source, target)`` field names, in the note type's order.
        masked: The targets whose text gets the answer hidden (:data:`MASK_FILTER`).
    """

    pairs: tuple[tuple[str, str], ...] = ()
    masked: frozenset[str] = frozenset()

    @classmethod
    def of_group(
        cls,
        pair: SwapGroup,
        fields: Sequence[str],
        *,
        kinds: Mapping[str, str | None],
        mask: bool = False,
    ) -> FieldSwap:
        """The fields ``pair`` (a swap group) puts in place of others on one showing.

        Its pair and each linked pair, in each direction they swap; a group stored before linked
        pairs takes its pair's companions instead (:meth:`companions`). ``mask``: hide the answer
        in the targets that hold text.
        """
        if pair.implied:
            implied = cls.companions(
                fields,
                pair.source,
                pair.target,
                kinds=kinds,
                audio_only=pair.implied == IMPLIED_AUDIO,
                mask=mask,
            )
            if pair.both:
                reverse = tuple((b, a) for a, b in implied.pairs)
                return cls._of(implied.pairs + reverse, kinds, mask)
            return implied
        names = set(fields)
        pairs = [
            (a, b)
            for row in pair.rows()
            for a, b in row.mapping()
            if a in names and b in names
        ]
        return cls._of(tuple(pairs), kinds, mask)

    @classmethod
    def _of(
        cls,
        pairs: tuple[tuple[str, str], ...],
        kinds: Mapping[str, str | None],
        mask: bool,
    ) -> FieldSwap:
        masked = frozenset(b for _a, b in pairs if mask and kinds.get(b) == KIND_TEXT)
        return cls(pairs, masked)

    @classmethod
    def companions(
        cls,
        fields: Sequence[str],
        source: str,
        target: str,
        *,
        kinds: Mapping[str, str | None],
        audio_only: bool = False,
        mask: bool = False,
    ) -> FieldSwap:
        """``source -> target``, plus every ``"<source> (x)" -> "<target> (x)"`` that exists.

        Args:
            fields: The note type's fields.
            source: The field the template shows.
            target: The field to show instead.
            kinds: Each field's kind (:class:`~omnia.core.language.notes.FieldKind`).
            audio_only: Keep only the pairs that hold audio (a card's back audio).
            mask: Hide the answer in the targets that hold text.
        """
        names = set(fields)
        pairs: list[tuple[str, str]] = []
        if source in names and target in names and source != target:
            pairs.append((source, target))
        head = f"{source} ("
        for name in fields:
            if name.startswith(head) and name.endswith(")"):
                other = target + name[len(source) :]
                if other in names and other != name:
                    pairs.append((name, other))
        if audio_only:
            pairs = [
                (a, b) for a, b in pairs if KIND_AUDIO in (kinds.get(a), kinds.get(b))
            ]
        masked = frozenset(b for _a, b in pairs if mask and kinds.get(b) == KIND_TEXT)
        return cls(tuple(pairs), masked)

    def held_by(self, note_fields: Mapping[str, str]) -> FieldSwap:
        """Only the pairs whose target this note fills: an empty one keeps its source. A
        two-way exchange (``↔``) is kept whole or not at all: with one side empty, swapping
        only the other way would show the filled field in both places."""

        def filled(name: str) -> bool:
            return bool(str(note_fields.get(name, "") or "").strip())

        swapped = set(self.pairs)
        pairs = tuple(
            (a, b)
            for a, b in self.pairs
            if filled(b) and ((b, a) not in swapped or filled(a))
        )
        targets = {b for _a, b in pairs}
        return FieldSwap(pairs, frozenset(self.masked & targets))

    @property
    def is_empty(self) -> bool:
        """Nothing is swapped."""
        return not self.pairs


class TemplateRewriter:
    """Rewrites a card template's source: swaps fields, adds a typing box."""

    def swap(self, source: str, swap: FieldSwap) -> str:
        """``source`` with every swappable use of a source field pointing at its target.

        A masked target gets :data:`MASK_FILTER` as its OUTERMOST filter, so it runs last, on
        what the other filters made of the field.
        """
        mapping = dict(swap.pairs)
        if not mapping:
            return source

        def replace(match: re.Match[str]) -> str:
            inner = match.group(1)
            stripped = inner.strip()
            if stripped and stripped[0] in _SECTION_MARKS:
                name = stripped[1:].strip()
                if name in mapping:
                    return "{{" + stripped[0] + mapping[name] + "}}"
                return match.group(0)
            *mods, name = inner.split(":")
            name = name.strip()
            if name not in mapping or _FIXED & {m.strip() for m in mods}:
                return match.group(0)
            target = mapping[name]
            filters = [m.strip() for m in mods]
            if target in swap.masked:
                filters.insert(0, MASK_FILTER)
            return "{{" + ":".join([*filters, target]) + "}}"

        return _TAG.sub(replace, source)

    def with_item(self, source: str, item_field: str, sound_field: str) -> str:
        """A back ``source`` for a Level-2 round: the item named, and only its clip played.

        Every use of ``sound_field`` that a swap would reach plays the item's clip
        (:data:`CLIP_FILTER`); when the back plays none, the clip is added after the item's
        line (:data:`ITEM_FILTER`), both through ``item_field`` (a field the note type has).
        """
        played = bool(sound_field) and sound_field in self.shown_fields(source)
        if played:
            source = self._filtered(source, sound_field, CLIP_FILTER)
        added = f"{{{{{ITEM_FILTER}:{item_field}}}}}"
        if not played:
            added += f"{{{{{CLIP_FILTER}:{item_field}}}}}"
        return f"{source}\n{added}"

    @staticmethod
    def _filtered(source: str, name: str, filter_name: str) -> str:
        """``source`` with ``filter_name`` the outermost filter of every swappable use of ``name``."""

        def replace(match: re.Match[str]) -> str:
            inner = match.group(1)
            stripped = inner.strip()
            if not stripped or stripped[0] in _SECTION_MARKS:
                return match.group(0)
            *mods, field = inner.split(":")
            if field.strip() != name or _FIXED & {m.strip() for m in mods}:
                return match.group(0)
            return (
                "{{" + ":".join([filter_name, *(m.strip() for m in mods), name]) + "}}"
            )

        return _TAG.sub(replace, source)

    @staticmethod
    def has_type_box(source: str, answer_field: str) -> bool:
        """``source`` already asks to type ``answer_field`` (``{{type:…:<field>}}``)."""
        for inner in _TAG.findall(source):
            *mods, name = inner.split(":")
            if name.strip() == answer_field and "type" in {m.strip() for m in mods}:
                return True
        return False

    def add_type_box(self, source: str, answer_field: str) -> str:
        """``source`` with ``{{type:<answer_field>}}`` appended, unless it asks for it already."""
        if self.has_type_box(source, answer_field):
            return source
        return f"{source}\n{{{{type:{answer_field}}}}}"

    @staticmethod
    def markup_fields(source: str) -> set[str]:
        """The fields ``source`` uses inside markup: a tag's attribute (``<audio
        src="{{Clip}}">``), a ``<script>`` or a ``<style>``, where only the kind it holds now can work. A use
        through ``type:`` or ``cloze:`` is left out: a swap leaves it as it is.
        """
        spans = [m.span() for m in _SCRIPT.finditer(source)]
        spans += [m.span() for m in _HTML_TAG.finditer(source)]
        found: set[str] = set()
        for match in _TAG.finditer(source):
            stripped = match.group(1).strip()
            if not stripped or stripped[0] in _SECTION_MARKS:
                continue
            *mods, name = stripped.split(":")
            name = name.strip()
            if _FIXED & {m.strip() for m in mods}:
                continue
            if any(start <= match.start() < end for start, end in spans):
                found.add(name)
        return found

    @staticmethod
    def shown_fields(source: str) -> list[str]:
        """The fields ``source`` shows where a swap reaches them, in order of first use.

        A field used only through ``type:`` or ``cloze:``, or only in sections that test it, is
        left out: a swap would leave it as it is. Special fields (``FrontSide``, ``Tags``) are
        listed like any other name; a caller keeps the note type's own.
        """
        found: list[str] = []
        for inner in _TAG.findall(source):
            stripped = inner.strip()
            if not stripped or stripped[0] in _SECTION_MARKS:
                continue
            *mods, name = inner.split(":")
            name = name.strip()
            if name and not _FIXED & {m.strip() for m in mods} and name not in found:
                found.append(name)
        return found
