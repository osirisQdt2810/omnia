"""The marks that say which block of a card template shows which field (:class:`TemplateMarks`).

A template marks a field's block ``data-omnia-field="<field>"`` so a feature can find it on the
card (Voice Answer's "Hide" folds it), and ``data-omnia-field-also="<field>"`` whatever else
gives that field away. This reads whether one card's back marks a field, and writes the mark
into the source where it can: only the mark is added, every other character stays as it was.

The source is walked as a browser would read it: scripts, styles and comments are not text, an
element that is hidden shows nothing, and only what the learner sees on the card is marked.

Pure stdlib, no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

import html
import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from enum import Enum

#: The mark of a field's block, and of whatever else gives its items away.
MARK = "data-omnia-field"
ALSO = "data-omnia-field-also"

_TOKEN = re.compile(
    r"(?P<comment><!--.*?(?:-->|\Z))"
    r"|(?P<raw><(?P<raw_name>script|style|textarea|title)\b"
    r"(?:\"[^\"]*\"|'[^']*'|[^'\">])*>.*?(?:</(?P=raw_name)\s*>|\Z))"
    r"|(?P<tag><(?P<close>/?)(?P<name>[a-z][^\s/>{]*)(?:\"[^\"]*\"|'[^']*'|[^'\">])*>)"
    r"|(?P<ref>\{\{[^{}]+\}\})",
    re.DOTALL | re.IGNORECASE,
)
_REFERENCE = re.compile(r"\{\{([^{}]+)\}\}")
_ATTRIBUTE = re.compile(
    r"([^\s\"'>/=]+)(?:\s*=\s*(\"[^\"]*\"|'[^']*'|[^\s\"'>]+))?", re.DOTALL
)
#: A mark a script writes into the page itself.
_SCRIPTED = re.compile(rf"{MARK}\s*=\s*\\?([\"'])(.*?)\\?\1", re.DOTALL)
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
#: What may carry the mark itself when the field is all it holds.
_HOLDERS = frozenset({"div", "span", "td", "p", "section"})
#: No ``div`` directly inside these, nor anywhere inside a paragraph or a heading.
_INLINE = frozenset(
    [
        "span",
        "a",
        "b",
        "i",
        "em",
        "strong",
        "u",
        "s",
        "small",
        "big",
        "sub",
        "sup",
        "mark",
        "code",
        "kbd",
        "font",
        "label",
        "button",
        "cite",
        "q",
        "abbr",
        "del",
        "ins",
        "bdi",
        "bdo",
        "ruby",
        "rt",
        "pre",
        "summary",
    ]
)
_TEXT_ONLY = frozenset(["p", "h1", "h2", "h3", "h4", "h5", "h6"])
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


class MarkState(Enum):
    """How one card's back shows a field, for the mark."""

    #: It is not on the card: there is nothing to mark.
    ABSENT = "absent"
    MARKED = "marked"
    #: It is not marked, and :meth:`TemplateMarks.marking` can.
    MARKABLE = "markable"
    #: It is not marked and the back does not write it in its own text (the front side or a
    #: script does): only its author knows what to mark.
    BY_HAND = "by_hand"


@dataclass
class _Element:
    """An open element: its name, and its attributes (names lower-case, values unescaped)."""

    name: str
    attributes: dict[str, str]

    @property
    def unseen(self) -> bool:
        return "hidden" in self.attributes or bool(
            _DISPLAY_NONE.search(self.attributes.get("style", ""))
        )


@dataclass
class _Reading:
    """What one source says of a field."""

    marked: bool = False
    followed: bool = False
    #: It is used where the card's text does not show it (a script, an attribute, a hidden part).
    elsewhere: bool = False
    #: ``(where, what to insert)`` that marks each reference shown and not covered yet.
    edits: list[tuple[int, str]] = field(default_factory=list)


class TemplateMarks:
    """The field marks of one card's back.

    Args:
        back: The back template's source.
        front: The front template's source: the back shows it through ``{{FrontSide}}``.
    """

    def __init__(self, back: str, front: str = "") -> None:
        self._back = back
        self._front = front if any(_names(back, "FrontSide")) else ""

    def state(self, name: str) -> MarkState:
        """How this back shows the field ``name``. One mark of it is enough: the template's
        author chose the block."""
        back, front = _read(self._back, name), _read(self._front, name)
        if back.marked or front.marked:
            return MarkState.MARKED
        if back.edits:
            return MarkState.MARKABLE
        if front.edits:
            return MarkState.BY_HAND
        if back.followed or front.followed:
            return MarkState.MARKED  # all it shows of the field is hidden with it
        if back.elsewhere or front.elsewhere:
            return MarkState.BY_HAND
        return MarkState.ABSENT

    def marking(self, name: str) -> str:
        """The back's source with each place that shows ``name`` marked; as it is unless
        :meth:`state` says it can be."""
        if self.state(name) is not MarkState.MARKABLE:
            return self._back
        pieces: list[str] = []
        at = 0
        for where, text in _read(self._back, name).edits:
            pieces += (self._back[at:where], text)
            at = where
        return "".join((*pieces, self._back[at:]))


def _names(text: str, name: str) -> Iterator[bool]:
    """True for each reference in ``text`` that shows the field ``name``."""
    for inner in _REFERENCE.findall(text):
        if _shows(inner, name):
            yield True


def _shows(inner: str, name: str) -> bool:
    """Whether the tag ``{{inner}}`` puts the field ``name`` on the card: not a conditional, a
    comment, a typing box (it asks for the field) or a spoken field (it plays it)."""
    if inner.strip()[:1] in ("#", "^", "/", "!", "="):
        return False
    *filters, shown = (part.strip() for part in inner.split(":"))
    return shown == name and not any(
        part.split(" ")[0] in ("type", "tts") for part in filters
    )


def _read(source: str, name: str) -> _Reading:
    """Walk ``source`` once: the marks of ``name``, and where its references are."""
    reading = _Reading()
    tokens = list(_TOKEN.finditer(source))
    open_: list[_Element] = []
    for index, token in enumerate(tokens):
        text = token.group(0)
        if token.group("comment"):
            continue
        if token.group("raw"):
            if token.group("raw_name").lower() == "style":
                continue
            if any(
                html.unescape(found.group(2)) == name
                for found in _SCRIPTED.finditer(text)
            ):
                reading.marked = True
            reading.elsewhere |= any(_names(text, name))
        elif token.group("tag"):
            _open_or_close(open_, token, name, reading)
        elif token.group("ref") and _shows(text[2:-2], name):
            _place(source, tokens, index, open_, name, reading)
    return reading


def _open_or_close(
    open_: list[_Element], token: re.Match[str], name: str, reading: _Reading
) -> None:
    """Follow one tag: the elements open after it, and the marks and references it carries."""
    tag = token.group("name").lower()
    if token.group("close"):
        for index in range(len(open_) - 1, -1, -1):
            if open_[index].name == tag:
                del open_[index:]
                return
        return
    text = token.group("tag")
    element = _Element(tag, _attributes(text[1 + len(tag) : -1]))
    reading.marked |= element.attributes.get(MARK) == name
    reading.followed |= element.attributes.get(ALSO) == name
    played = tag in _PLAYED or any(e.name in _PLAYED for e in open_)
    reading.elsewhere |= not played and any(_names(text, name))
    if tag in _ENDS_PARAGRAPH:
        for index, each in enumerate(open_):
            if each.name == "p":
                del open_[index:]
                break
    if tag not in _VOID:
        open_.append(element)


def _attributes(text: str) -> dict[str, str]:
    """An opening tag's attributes; the first of a name counts, as in a browser."""
    found: dict[str, str] = {}
    for match in _ATTRIBUTE.finditer(text):
        value = match.group(2) or ""
        if value[:1] in ("'", '"'):
            value = value[1:-1]
        found.setdefault(match.group(1).lower(), html.unescape(value))
    return found


def _place(
    source: str,
    tokens: list[re.Match[str]],
    index: int,
    open_: list[_Element],
    name: str,
    reading: _Reading,
) -> None:
    """Note one reference of ``name`` in the text: what marks it, or why nothing does."""
    if any(element.name in _PLAYED for element in open_):
        return
    if any(element.attributes.get(ALSO) == name for element in open_):
        return
    if any(element.unseen or element.name in _CLOSED for element in open_) or (
        open_ and open_[-1].name in _ROWS_ONLY
    ):
        reading.elsewhere = True
        return
    token = tokens[index]
    value = html.escape(name, quote=True)
    holder = _holder(source, tokens, index)
    if holder is not None:
        reading.edits.append((holder, f' {MARK}="{value}"'))
        return
    inline = bool(open_) and (
        open_[-1].name in _INLINE or any(e.name in _TEXT_ONLY for e in open_)
    )
    wrap = "span" if inline else "div"
    reading.edits.append((token.start(), f'<{wrap} {MARK}="{value}">'))
    reading.edits.append((token.end(), f"</{wrap}>"))


def _holder(source: str, tokens: list[re.Match[str]], index: int) -> int | None:
    """Where the mark goes in the opening tag of the element that holds this reference and
    nothing else; None when there is none, or it is another field's block."""
    if not 0 < index < len(tokens) - 1:
        return None
    before, token, after = tokens[index - 1], tokens[index], tokens[index + 1]
    if not (before.group("tag") and after.group("tag")):
        return None
    tag = before.group("name").lower()
    alone = (
        tag in _HOLDERS
        and not before.group("close")
        and after.group("close")
        and after.group("name").lower() == tag
        and not source[before.end() : token.start()].strip()
        and not source[token.end() : after.start()].strip()
    )
    if not alone or MARK in _attributes(before.group("tag")[1 + len(tag) : -1]):
        return None
    return before.end("name")
