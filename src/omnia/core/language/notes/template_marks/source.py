"""A card template's source, walked once as a browser would read it (:class:`TemplateSource`).

Scripts, styles and comments are not text, an element that is hidden shows nothing, and a tag's
attributes are not the card. What cannot be read as a tag ends the walk: nothing after it is
taken for text, so nothing is ever written inside it.

Pure stdlib, no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

import html
import re
from collections.abc import Iterator
from dataclasses import dataclass, field

#: A tag's attributes as a browser ends them: a quote counts only after ``=``.
_INSIDE = r"(?:[^>=]|=\s*\"[^\"]*\"|=\s*'[^']*'|=(?!\s*[\"']))*"
TOKEN = re.compile(
    r"(?P<comment><!--.*?(?:-->|\Z))"
    rf"|(?P<raw><(?P<raw_name>script|style|textarea|title)\b{_INSIDE}>"
    r".*?(?:</(?P=raw_name)\s*>|\Z))"
    rf"|(?P<tag><(?P<close>/?)(?P<name>[a-z][^\s/>{{]*){_INSIDE}>)"
    r"|(?P<broken></?[a-z])"
    r"|(?P<ref>\{\{[^{}]+\}\})",
    re.DOTALL | re.IGNORECASE,
)
ATTRIBUTE = re.compile(
    r"([^\s\"'>/=]+)(?:\s*=\s*(\"[^\"]*\"|'[^']*'|[^\s>]+))?", re.DOTALL
)
_REFERENCE = re.compile(r"\{\{([^{}]+)\}\}")
_DISPLAY_NONE = re.compile(r"display\s*:\s*none", re.IGNORECASE)

_VOID = frozenset(
    [
        "area",
        "base",
        "br",
        "col",
        "embed",
        "hr",
        "img",
        "input",
        "link",
        "meta",
        "source",
        "track",
        "wbr",
    ]
)
#: Played, not read: a field there is not on the card to hide.
_PLAYED = frozenset({"audio", "video"})
#: Text there is not the card's own, or an element added there breaks it.
_CLOSED = frozenset(
    ["template", "noscript", "select", "svg", "math", "object", "iframe"]
)
#: Only rows and cells go directly inside these (a cell is a place like any other).
_ROWS_ONLY = frozenset(["table", "thead", "tbody", "tfoot", "tr", "colgroup"])
#: An opening tag of one of these ends an open paragraph.
_ENDS_PARAGRAPH = frozenset(
    [
        "address",
        "article",
        "aside",
        "blockquote",
        "details",
        "div",
        "dl",
        "fieldset",
        "figure",
        "footer",
        "form",
        "h1",
        "h2",
        "h3",
        "h4",
        "h5",
        "h6",
        "header",
        "hr",
        "main",
        "nav",
        "ol",
        "p",
        "pre",
        "section",
        "table",
        "ul",
    ]
)


def shown_field(inner: str) -> str:
    """The field the tag ``{{inner}}`` puts on the card; "" for a conditional, a comment, a
    typing box (it asks for the field) or a spoken field (it plays it)."""
    if inner.strip()[:1] in ("#", "^", "/", "!", "="):
        return ""
    *filters, shown = (part.strip() for part in inner.split(":"))
    if any(part.split(" ")[0] in ("type", "tts") for part in filters):
        return ""
    return shown


def shown_fields(text: str) -> Iterator[str]:
    """Each field a reference anywhere in ``text`` puts there."""
    for inner in _REFERENCE.findall(text):
        name = shown_field(inner)
        if name:
            yield name


@dataclass(eq=False)
class Element:
    """One element: its name, its attributes (names lower-case, values unescaped), where its
    opening tag starts and where its name ends."""

    name: str
    attributes: dict[str, str]
    start: int
    name_end: int
    parent: Element | None
    #: Its words and fields, in order (its elements' too).
    words: list[str] = field(default_factory=list)
    #: How many things it holds directly: words, fields, elements.
    parts: int = 0

    def line(self) -> Iterator[Element]:
        """It, then every element around it."""
        at: Element | None = self
        while at is not None:
            yield at
            at = at.parent

    @property
    def seen(self) -> bool:
        """Whether the card shows it, as far as its source says."""
        return not any(
            each.name in _CLOSED
            or each.name in _PLAYED
            or "hidden" in each.attributes
            or _DISPLAY_NONE.search(each.attributes.get("style", ""))
            for each in self.line()
        )

    @property
    def played(self) -> bool:
        return any(each.name in _PLAYED for each in self.line())

    @property
    def outline(self) -> str:
        """Its words and fields as one line."""
        return " ".join(" ".join(self.words).split())


@dataclass(eq=False)
class Reference:
    """One place the card shows a field: ``source[start:end]``."""

    name: str
    start: int
    end: int
    parent: Element | None

    def within(self, element: Element) -> bool:
        return self.parent is not None and element in self.parent.line()


class TemplateSource:
    """The elements of a template, the places that show its fields, and what else uses them.

    Args:
        text: The template's source.
    """

    def __init__(self, text: str) -> None:
        self.text = text
        #: Every element but the void ones, in order.
        self.elements: list[Element] = []
        #: Where the learner sees a field, in order.
        self.places: list[Reference] = []
        #: The fields used where the card's text does not show them (a script, an attribute, a
        #: hidden part, straight inside a table's rows).
        self.elsewhere: set[str] = set()
        #: Its scripts' own code.
        self.scripts: list[str] = []
        self._read()

    def shown(self, name: str) -> list[Reference]:
        """The places the learner sees the field ``name``."""
        return [place for place in self.places if place.name == name]

    def holder(self, place: Reference) -> Element | None:
        """The element that holds ``place`` and nothing else, if one does."""
        parent = place.parent
        return parent if parent is not None and parent.parts == 1 else None

    def _read(self) -> None:
        text = self.text
        inside: Element | None = None
        at = 0
        for token in TOKEN.finditer(text):
            self._say(html.unescape(text[at : token.start()]), inside)
            at = token.end()
            if token.group("broken"):
                self.elsewhere |= set(shown_fields(text[token.start() :]))
                return
            if token.group("raw"):
                if token.group("raw_name").lower() != "style":
                    self.scripts.append(token.group(0))
                    self.elsewhere |= set(shown_fields(token.group(0)))
            elif token.group("tag"):
                inside = self._tag(token, inside)
            elif token.group("ref"):
                self._reference(token, inside)
        self._say(html.unescape(text[at:]), inside)

    def _tag(self, token: re.Match[str], inside: Element | None) -> Element | None:
        """Follow one tag; the innermost open element after it."""
        name = token.group("name").lower()
        if token.group("close"):
            for each in inside.line() if inside else ():
                if each.name == name:
                    return each.parent
            return inside
        if name in _ENDS_PARAGRAPH and inside is not None:
            for each in inside.line():
                if each.name == "p":
                    inside = each.parent
                    break
        if inside is not None:
            inside.parts += 1
        element = Element(
            name,
            attributes(token.group(0)[1 + len(name) : -1]),
            token.start(),
            token.end("name"),
            inside,
        )
        if not element.played:
            self.elsewhere |= set(shown_fields(token.group(0)))
        if name in _VOID:
            return inside
        self.elements.append(element)
        return element

    def _reference(self, token: re.Match[str], inside: Element | None) -> None:
        name = shown_field(token.group(0)[2:-2])
        if not name:
            if token.group(0)[2:].lstrip()[:1] not in ("#", "^", "/", "!"):
                self._say(" ", inside, always=True)  # a typing box, a spoken field
            return
        if inside is not None and inside.played:
            return
        self._say(f"{{{{{name}}}}}", inside)
        if inside is not None and (not inside.seen or inside.name in _ROWS_ONLY):
            self.elsewhere.add(name)
            return
        self.places.append(Reference(name, token.start(), token.end(), inside))

    @staticmethod
    def _say(text: str, inside: Element | None, *, always: bool = False) -> None:
        """Count ``text`` among what ``inside`` holds and says."""
        if inside is None or not (always or text.strip()):
            return
        inside.parts += 1
        for each in inside.line():
            each.words.append(text)


def attributes(text: str) -> dict[str, str]:
    """An opening tag's attributes; the first of a name counts, as in a browser."""
    found: dict[str, str] = {}
    for match in ATTRIBUTE.finditer(text):
        value = match.group(2) or ""
        if value[:1] in ("'", '"'):
            value = value[1:-1]
        found.setdefault(match.group(1).lower(), html.unescape(value))
    return found
