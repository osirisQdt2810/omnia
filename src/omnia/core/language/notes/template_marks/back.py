"""One card's back with the marks its fields should have (:class:`TemplateMarks`).

Pure stdlib, no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

import html
import re
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from enum import Enum

from omnia.core.language.notes.template_marks.blocks import (
    Target,
    TemplateBlock,
    TemplateBlocks,
    outermost,
)
from omnia.core.language.notes.template_marks.source import (
    ATTRIBUTE,
    TOKEN,
    Element,
    Reference,
    TemplateSource,
)

#: The mark of a field's block, and of what hides and shows with it (fields joined by ``:``,
#: which no field name can hold).
MARK = "data-omnia-field"
ALSO = "data-omnia-field-also"
_BETWEEN = ":"
#: The element put around a field that no element holds alone: it has no box of its own, so the
#: card looks as it did.
_WRAP = "data-omnia-wrap"
_WRAPPED = re.compile(rf"<span {_WRAP} [^<>]*>(\{{\{{[^{{}}]+\}}\}})</span>")
#: A mark a script puts on the page itself: written in a tag, or set on an element.
_SCRIPTED = re.compile(
    rf"<[a-z][^<>]*\s{MARK}\s*=\s*\\?([\"'])(?P<tag>.*?)\\?\1"
    rf"|setAttribute\(\s*([\"']){MARK}\3\s*,\s*([\"'])(?P<set>.*?)\4"
    r"|dataset\.omniaField\s*=\s*([\"'])(?P<data>.*?)\6",
    re.DOTALL | re.IGNORECASE,
)


class MarkState(Enum):
    """How one card's back shows a field, for the mark."""

    #: It is not on the card: there is nothing to mark.
    ABSENT = "absent"
    #: Omnia can mark it.
    MARKABLE = "markable"
    #: The back does not write it in its own text, but its author marked its block.
    MARKED = "marked"
    #: The front side or a script shows it, and no block is marked: Omnia cannot hide it.
    OUT_OF_REACH = "out_of_reach"


@dataclass
class _Marks:
    """What one block is marked with."""

    own: str = ""
    also: list[str] = field(default_factory=list)

    def written(self) -> str:
        # A field's own block follows that field alone, so its button always works.
        if self.own:
            return f'{MARK}="{html.escape(self.own, quote=True)}"'
        names = _BETWEEN.join(dict.fromkeys(self.also))
        return f'{ALSO}="{html.escape(names, quote=True)}"'


class TemplateMarks:
    """The field marks of one card's back.

    A mark of a field Omnia could mark itself is Omnia's, and so is every
    ``data-omnia-field-also``; a mark of any other field is the template author's and stays.

    Args:
        back: The back template's source.
        front: The front template's source: the back shows it through ``{{FrontSide}}``.
    """

    def __init__(self, back: str, front: str = "") -> None:
        self._source = TemplateSource(_unmarked(back))
        self._blocks = TemplateBlocks(self._source)
        shows_front = bool(self._source.shown("FrontSide"))
        self._front = TemplateSource(front if shows_front else "")
        self._by_author = _marked_names(self._source) | _marked_names(self._front)

    def state(self, name: str) -> MarkState:
        """How this back shows the field ``name``."""
        if self._source.shown(name):
            return MarkState.MARKABLE
        if name in self._by_author:
            return MarkState.MARKED
        if (
            self._front.shown(name)
            or name in self._source.elsewhere
            or name in self._front.elsewhere
        ):
            return MarkState.OUT_OF_REACH
        return MarkState.ABSENT

    def blocks(self, name: str) -> list[TemplateBlock]:
        """The blocks the learner can hide with the field ``name``; none when it cannot be
        hidden itself."""
        if self.state(name) not in (MarkState.MARKABLE, MarkState.MARKED):
            return []
        return self._blocks.beside(name)

    def marked(
        self,
        fields: Iterable[str],
        hide_with: Mapping[str, Sequence[str]] | None = None,
    ) -> str:
        """The back's source with ``fields`` marked, and no other mark of Omnia's.

        A field's first place is its block, the others follow it. ``hide_with`` names the
        blocks (:class:`~.blocks.TemplateBlock` keys) that follow it too; one that holds the
        field's first place becomes its block instead, so its button stays outside.
        """
        marks: dict[Target, _Marks] = {}
        for name in dict.fromkeys(fields):
            chosen = [
                target
                for key in (hide_with or {}).get(name, ())
                for target in self._blocks.find(key)
            ]
            places = self._source.shown(name)
            if places:
                self._mark(name, places, chosen, marks)
            elif name in self._by_author:
                for target in chosen:
                    marks.setdefault(target, _Marks()).also.append(name)
        return self._write(marks)

    def _mark(
        self,
        name: str,
        places: Sequence[Reference],
        chosen: Sequence[Target],
        marks: dict[Target, _Marks],
    ) -> None:
        """Mark one field: its block, and every other place and chosen block after it."""
        first = self._target(places[0])
        around = outermost(chosen, places[0])
        if around is not None and self._free(around, marks):
            first = around
        marks.setdefault(first, _Marks()).own = name
        followers: list[Target] = [
            target for target in chosen if not _covers(target, places[0])
        ]
        for place in places[1:]:
            if not any(_covers(target, place) for target in (first, *followers)):
                followers.append(self._target(place))
        for target in followers:
            if target is not first and not _covers(first, target):
                marks.setdefault(target, _Marks()).also.append(name)

    def _target(self, place: Reference) -> Target:
        """What carries a place's mark: the element that holds it alone, else the place."""
        holder = self._source.holder(place)
        if holder is None or MARK in holder.attributes:
            return place
        return holder

    @staticmethod
    def _free(element: Element, marks: Mapping[Target, _Marks]) -> bool:
        """Whether ``element`` is no other field's block."""
        taken = element in marks and bool(marks[element].own)
        return not taken and MARK not in element.attributes

    def _write(self, marks: Mapping[Target, _Marks]) -> str:
        """The source with ``marks`` written in, everything else as it is."""
        edits: list[tuple[int, str]] = []
        for target, mark in marks.items():
            if isinstance(target, Element):
                edits.append((target.name_end, f" {mark.written()}"))
            else:
                tag = f'<span {_WRAP} {mark.written()} style="display:contents">'
                edits += ((target.start, tag), (target.end, "</span>"))
        text = self._source.text
        pieces: list[str] = []
        at = 0
        for where, piece in sorted(edits, key=lambda edit: edit[0]):
            pieces += (text[at:where], piece)
            at = where
        return "".join((*pieces, text[at:]))


def _covers(block: Target, target: Target) -> bool:
    """Whether ``target`` is ``block`` or inside it."""
    if block is target:
        return True
    return (
        isinstance(block, Element)
        and target.parent is not None
        and block in target.parent.line()
    )


def _marked_names(source: TemplateSource) -> set[str]:
    """The fields ``source`` marks a block of, in its elements or from a script."""
    names = {e.attributes[MARK] for e in source.elements if MARK in e.attributes}
    for script in source.scripts:
        for found in _SCRIPTED.finditer(script):
            name = found.group("tag") or found.group("set") or found.group("data") or ""
            names.add(html.unescape(name))
    return names


def _unmarked(back: str) -> str:
    """``back`` with no mark of Omnia's: the marks of the fields it shows, every follower and
    every element Omnia added."""
    if MARK not in back and _WRAP not in back:
        return back
    bare = _without(_WRAPPED.sub(r"\1", back), lambda _name: True)
    shown = {place.name for place in TemplateSource(bare).places}
    return _without(_WRAPPED.sub(r"\1", back), lambda name: name in shown)


def _without(source: str, ours: Callable[[str], bool]) -> str:
    """``source`` with no follower mark, and no mark of a field ``ours`` says is."""

    def clean(token: re.Match[str]) -> str:
        text = token.group(0)
        if not token.group("tag") or token.group("close") or MARK not in text:
            return text
        kept: list[str] = []
        at = 0
        for found in ATTRIBUTE.finditer(text, token.end("name") - token.start()):
            attribute = found.group(1).lower()
            value = html.unescape((found.group(2) or "").strip("\"'"))
            if attribute == ALSO or (attribute == MARK and ours(value)):
                kept.append(text[at : found.start()].rstrip())
                at = found.end()
        return "".join((*kept, text[at:]))

    return TOKEN.sub(clean, source)
