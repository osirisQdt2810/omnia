"""The blocks of a card template a learner picks from, and how each is named
(:class:`TemplateBlocks`).

A block is an element the card shows, or a field written bare in the text. Its key is what the
settings store: ``#id``, else its tag and classes (tag, dot, class), told apart from others
alike by what it says (``div[Note {{Hint}}]``) and then by its place (``~2``). A field's is its
tag (``{{Hint}}``). A stored key that names no block now names nothing; a bare tag and classes
names every block alike.

Pure stdlib, no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterator, Sequence
from dataclasses import dataclass

from omnia.core.language.notes.template_marks.source import (
    Element,
    Reference,
    TemplateSource,
)

#: How much of what a block says goes into its key, and into its label.
_KEY_CHARS = 60
_LABEL_CHARS = 48
#: The whole card, and what is no block of it.
_NOT_BLOCKS = frozenset({"html", "head", "body"})
_FRONT = "FrontSide"

#: What a mark goes on.
Target = Element | Reference


@dataclass(frozen=True)
class TemplateBlock:
    """One block to pick: its key, and what the learner reads (what it says on the card)."""

    key: str
    label: str


class TemplateBlocks:
    """The blocks of one template.

    Args:
        source: The template, with no mark of Omnia's.
    """

    def __init__(self, source: TemplateSource) -> None:
        self._source = source
        self._elements = [
            each
            for each in source.elements
            if each.name not in _NOT_BLOCKS and each.seen
        ]
        self._keys = self._named()

    def find(self, key: str) -> list[Target]:
        """The blocks ``key`` names, in order."""
        found: list[Target] = [e for e in self._elements if self._keys[e] == key]
        found = found or [e for e in self._elements if _selector(e) == key]
        return found or [p for p in self._source.places if _tag(p.name) == key]

    def beside(self, name: str) -> list[TemplateBlock]:
        """The blocks that can hide with the field ``name``: all but its own, each once, the
        outermost of those that say the same."""
        places = self._source.shown(name)
        own = [self._source.holder(place) for place in places]
        targets = [e for e in self._elements if e not in own and self._offered(e)]
        # One around the field that says nothing else is the field's own again.
        targets = [e for e in targets if e.outline != _tag(name)]
        found = [
            TemplateBlock(self._keys[e], _label(e, self._keys[e])) for e in targets
        ]
        for place in self._source.places:
            # Shown by an offered block already, unless that one is around the field itself.
            offered = any(
                place.within(e) and not any(p.within(e) for p in places)
                for e in targets
            )
            alone = self._source.holder(place) in targets
            if place.name in (name, _FRONT) or alone or offered:
                continue
            found.append(TemplateBlock(_tag(place.name), _said(_tag(place.name))))
        return list({block.key: block for block in found}.values())

    def _offered(self, element: Element) -> bool:
        """Whether it is a block of its own: it says something the element around it does not
        say alone, or it is empty under a name no other has (a script may fill it; empty ones
        alike are spacers)."""
        if not element.outline:
            alone = self._keys[element] == _selector(element) != element.name
            return element.parts == 0 and alone
        around = element.parent
        return (
            around is None
            or around.name in _NOT_BLOCKS
            or around.outline != element.outline
        )

    def _named(self) -> dict[Element, str]:
        """Every block's key."""
        alike = Counter(_selector(e) for e in self._elements)
        keys: dict[Element, str] = {}
        taken: Counter[str] = Counter()
        for element in self._elements:
            key = _selector(element)
            if alike[key] > 1:
                key = f"{key}[{element.outline[:_KEY_CHARS]}]"
            taken[key] += 1
            keys[element] = key if taken[key] == 1 else f"{key}~{taken[key]}"
        return keys


def outermost(targets: Sequence[Target], place: Reference) -> Element | None:
    """The outermost of ``targets`` that ``place`` is inside."""
    around: Iterator[Element] = (
        e for e in targets if isinstance(e, Element) and place.within(e)
    )
    return min(around, key=lambda element: element.start, default=None)


def _selector(element: Element) -> str:
    """``#id``, else the tag and its classes; what a field fills in is left out."""
    own_id = element.attributes.get("id", "")
    if own_id and "{{" not in own_id:
        return f"#{own_id}"
    classes = [
        c for c in element.attributes.get("class", "").split() if c[:1].isalpha()
    ]
    return ".".join((element.name, *classes))


def _label(element: Element, key: str) -> str:
    says = _said(element.outline) or key
    return (
        says if len(says) <= _LABEL_CHARS else f"{says[: _LABEL_CHARS - 1].rstrip()}…"
    )


def _tag(name: str) -> str:
    return f"{{{{{name}}}}}"


def _said(outline: str) -> str:
    """What the learner reads: a field by its name, with no braces."""
    return outline.replace("{{", "").replace("}}", "")
