"""The Learning Quiz sample's card templates, rendered as Anki renders them, as a page for node.

What the tests need from Anki, without Anki:

* :class:`CardTemplate` is Anki's template language (``{{Field}}``, ``{{#Field}}``,
  ``{{^Field}}``): :meth:`~CardTemplate.render` fills a side in, and
  :meth:`~CardTemplate.makes_card` is Anki's rule for whether a front makes a card at all
  (rslib's ``template.rs``: some field reference with content, outside any section whose field
  is empty; a negated section's content counts only while its field is empty). A section on a
  name Anki fills in itself (``{{#Card}}``) counts as filled, as from Anki 26.9; 25.09 skipped
  it, so the helper is the stricter of the two.
* :class:`PageScript` turns a rendered side into JavaScript for ``tests/fake_dom.js``: the
  elements built under ``#qa`` as the reviewer puts them there, then the side's own scripts in
  order. A data script (``<script type="application/json">``) is not run: it is an element
  holding its text, as a browser keeps it. Flipping a card is rendering the back into the same page, so what a front leaves on
  ``window`` (the reviewer keeps its page) is still there.
"""

from __future__ import annotations

import html
import json
import re
from collections.abc import Mapping
from html.parser import HTMLParser
from typing import Any

from omnia.plugins.samples.sample_library.catalog.document import (
    DOCUMENT_FILE,
    SampleDocument,
)
from tests.conftest import REPO_ROOT

SAMPLE_DIR = REPO_ROOT / "docs" / "samples" / "learning-quiz"

_TAG = re.compile(r"\{\{(.*?)\}\}", re.S)
_EMPTY_HTML = re.compile(r"<br\s*/?>|<div>|</div>|&nbsp;|\s", re.I)
_VOID = frozenset({"br", "hr", "img", "input", "link", "meta"})
#: The ``type`` values a browser runs a ``<script>`` of; any other is data.
_JS_TYPES = frozenset({"", "text/javascript"})

# A parsed template: text, a field reference ("ref", name), or a section
# ("if" | "unless", name, children).
_Node = str | tuple[Any, ...]

#: Statements every page starts with: timers a test runs by hand, a clock it sets, ``#qa``.
PRELUDE = """
var timers = [];
setTimeout = function (fn, ms) { timers.push({fn: fn, ms: ms}); return timers.length; };
function runTimers() {
  var due = timers; timers = [];
  due.forEach(function (x) { x.fn(); });
  return due.map(function (x) { return x.ms; });
}
var clock = 100000;
Date.now = function () { return clock; };
// What a card declares to Omnia's voice input is kept apart from the calls a test checks
// (scores, flips): "declared" holds each declaration's data; "say" posts a spoken answer.
var declared = [];
var ankiPycmd = pycmd;
pycmd = function (msg, cb) {
  if (msg.indexOf('"plugin":"voice_input"') >= 0) {
    declared.push(JSON.parse(msg.slice("omnia:".length)).data);
    return;
  }
  return ankiPycmd(msg, cb);
};
function say(detail) { fire(document.body, "omnia-voice", {detail: detail}); }
var qa = make(document.body, "div", {id: "qa"});
function byClass(cls) { return document.querySelectorAll("." + cls); }
function textOf(id) { var n = document.getElementById(id); return n ? n.textContent : null; }
function optionIs(text) {
  return byClass("lq-opt").find(function (b) {
    var body = b.querySelector(".lq-pre") || b.querySelector(".lq-text");
    return body && body.textContent === text;
  });
}
function shown() {
  return byClass("lq-opt").map(function (b) {
    return (b.querySelector(".lq-pre") || b.querySelector(".lq-text")).textContent;
  });
}
function key(k, target) {
  var prevented = false;
  fire(target || document.body, "keydown", {key: k, preventDefault: function () { prevented = true; }});
  return prevented;
}
"""


def templates() -> dict[str, tuple[str, str]]:
    """``{name: (front, back)}`` of the shipped sample."""
    note_type = SampleDocument.read(SAMPLE_DIR / DOCUMENT_FILE).note_type
    assert note_type is not None
    return {t["name"]: (t["front"], t["back"]) for t in note_type["templates"]}


def field_text(value: Any) -> str:
    """A field as the importer writes it: lists and objects as HTML-escaped JSON."""
    if isinstance(value, str):
        return value
    return html.escape(json.dumps(value, ensure_ascii=False), quote=False)


class CardTemplate:
    """One side of a card template, parsed once."""

    def __init__(self, source: str) -> None:
        self._nodes = self._parse(source)

    def render(self, fields: Mapping[str, str]) -> str:
        """The side's HTML with ``fields`` filled in (a missing field is empty)."""
        return self._render(self._nodes, fields)

    def makes_card(self, fields: Mapping[str, str]) -> bool:
        """Whether this FRONT makes a card for a note holding ``fields`` (Anki's rule)."""
        filled = {name for name, value in fields.items() if not _is_empty(value)}
        return self._renders_a_field(self._nodes, filled | _ANKI_FILLED)

    @staticmethod
    def _parse(source: str) -> list[_Node]:
        root: list[_Node] = []
        stack: list[tuple[str, list[_Node]]] = [("", root)]
        at = 0
        for match in _TAG.finditer(source):
            stack[-1][1].append(source[at : match.start()])
            at = match.end()
            tag = match.group(1).strip()
            if tag[:1] in "#^":
                children: list[_Node] = []
                kind = "if" if tag[0] == "#" else "unless"
                stack[-1][1].append((kind, tag[1:].strip(), children))
                stack.append((tag[1:].strip(), children))
            elif tag[:1] == "/":
                name, _ = stack.pop()
                assert name == tag[1:].strip(), f"{{{{/{name}}}}} expected, got {tag!r}"
            else:
                stack[-1][1].append(("ref", tag.split(":")[-1].strip()))
        stack[-1][1].append(source[at:])
        assert len(stack) == 1, f"unclosed section {stack[-1][0]!r}"
        return root

    @classmethod
    def _render(cls, nodes: list[_Node], fields: Mapping[str, str]) -> str:
        out = []
        for node in nodes:
            if isinstance(node, str):
                out.append(node)
            elif node[0] == "ref":
                out.append(fields.get(node[1], ""))
            elif (node[0] == "if") != _is_empty(fields.get(node[1], "")):
                out.append(cls._render(node[2], fields))
        return "".join(out)

    @classmethod
    def _renders_a_field(cls, nodes: list[_Node], filled: set[str]) -> bool:
        for node in nodes:
            if isinstance(node, str):
                continue
            if node[0] == "ref" and node[1] in filled:
                return True
            if (
                node[0] == "if"
                and node[1] in filled
                and cls._renders_a_field(node[2], filled)
            ):
                return True
            if (
                node[0] == "unless"
                and node[1] not in filled
                and cls._renders_a_field(node[2], filled)
            ):
                return True
        return False


class PageScript:
    """A rendered card side as statements for ``tests/fake_dom.js``."""

    @staticmethod
    def side(rendered: str) -> str:
        """Replace ``#qa``'s content with ``rendered`` and run its scripts, as the reviewer does."""
        builder = _PageBuilder()
        builder.feed(rendered)
        builder.close()
        return "\n".join(
            [
                "while (qa.children.length) { qa.removeChild(qa.children[0]); }",
                "(function () {",
                *builder.statements,
                "})();",
                *builder.scripts,
            ]
        )


class _PageBuilder(HTMLParser):
    """Collects ``make(...)`` statements for the elements and text, and the scripts' bodies."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.statements: list[str] = []
        self.scripts: list[str] = []
        self._parents = ["qa"]
        self._count = 0
        self._in_script = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = {key: value or "" for key, value in attrs}
        if tag == "script" and attributes.get("type", "") in _JS_TYPES:
            self._in_script = True
            self.scripts.append("")
            return
        name = f"n{self._count}"
        self._count += 1
        self.statements.append(
            f"var {name} = make({self._parents[-1]}, {json.dumps(tag)}, "
            f"{json.dumps(attributes)});"
        )
        if tag not in _VOID:
            self._parents.append(name)

    def handle_endtag(self, tag: str) -> None:
        if tag == "script" and self._in_script:
            self._in_script = False
        elif tag not in _VOID:
            self._parents.pop()

    def handle_data(self, data: str) -> None:
        if self._in_script:
            self.scripts[-1] += data
        elif data:
            self.statements.append(
                f'make({self._parents[-1]}, "#text", {{}}, {json.dumps(data)});'
            )


#: Names Anki fills in itself on every card: a section on one renders, and from Anki 26.9 its
#: content counts towards making the card.
_ANKI_FILLED = frozenset({"Card", "Deck", "Subdeck", "CardID", "Type"})


def _is_empty(value: str) -> bool:
    return not _EMPTY_HTML.sub("", value or "")
