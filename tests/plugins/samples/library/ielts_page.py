"""The IELTS samples' card templates as pages for node, and their shared blocks.

The IELTS note types share blocks of script and style, each between ``/* <name>:begin */`` and
``/* <name>:end */`` and copied byte for byte wherever it is used (:meth:`IeltsSample.block`
reads one and fails when two copies differ). :data:`PAGE` is what these cards use of a browser
beyond ``tests/fake_dom.js`` and the Learning Quiz page's :data:`PRELUDE`: text nodes
(``childNodes``, ``nodeType``, ``nodeValue``), selector lists and descendants, ``innerHTML``
read and written, storage, focus and scrolling. :func:`run_page` runs statements in node on
it, as the ``run_in_page`` fixture does, for a module-scoped fixture; it skips without node.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from collections.abc import Mapping

import pytest

from omnia.plugins.samples.library.catalog.document import (
    DOCUMENT_FILE,
    SampleDocument,
)
from tests.conftest import REPO_ROOT
from tests.plugins.samples.library.learning_quiz_page import (
    PRELUDE,
    CardTemplate,
    PageScript,
)

SHIPPED = REPO_ROOT / "docs" / "samples"
_DOM = REPO_ROOT / "tests" / "fake_dom.js"

#: A browser's text nodes, innerHTML, storage, focus and scrolling, on top of fake_dom.js.
PAGE = r"""
// fake_dom.js keeps an element's own text beside its children; a browser holds it in a text
// node, which childNodes hands out here (made the first time it is asked for).
Object.defineProperty(Node.prototype, "childNodes", {
  get: function () {
    if (this.tagName !== "#TEXT" && this._text) {
      var t = new Node("#text");
      t._text = this._text;
      t.parentNode = this;
      this.children.unshift(t);
      this._text = "";
    }
    return this.children;
  },
});
// Selectors as a browser reads them: a list (a, b) and descendants (a b); text nodes match none.
function matchesAll(node, selector) {
  return selector.split(",").some(function (one) {
    var parts = one.trim().split(/\s+/), i = parts.length - 1;
    if (!matches(node, parts[i])) { return false; }
    for (var n = node.parentNode; n && i > 0; n = n.parentNode) {
      if (n.tagName && matches(n, parts[i - 1])) { i--; }
    }
    return i === 0;
  });
}
Node.prototype.querySelectorAll = function (s) {
  return this.all().filter(function (n) { return n.tagName !== "#TEXT" && matchesAll(n, s); });
};
Object.defineProperty(Node.prototype, "nodeType", { get: function () { return this.tagName === "#TEXT" ? 3 : 1; } });
Object.defineProperty(Node.prototype, "nodeValue", {
  get: function () { return this.tagName === "#TEXT" ? this._text : null; },
  set: function (v) { this._text = String(v); },
});
document.createTextNode = function (text) { var n = new Node("#text"); n._text = String(text); return n; };
var VOID = {br: 1, hr: 1, img: 1, input: 1, link: 1, meta: 1, source: 1, wbr: 1};
function escapeText(s) {
  return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/\u00a0/g, "&nbsp;");
}
function decodeText(s) {
  return s.replace(/&nbsp;/g, "\u00a0").replace(/&lt;/g, "<").replace(/&gt;/g, ">")
    .replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&amp;/g, "&");
}
function serialize(node) {
  if (node.tagName === "#TEXT") return escapeText(node._text);
  var tag = node.tagName.toLowerCase(), attrs = "";
  if (node.id) attrs += ' id="' + node.id + '"';
  if (node.className) attrs += ' class="' + node.className + '"';
  Object.keys(node.attrs).forEach(function (k) { attrs += " " + k + '="' + String(node.attrs[k]).replace(/"/g, "&quot;") + '"'; });
  return "<" + tag + attrs + ">" + (VOID[tag] ? "" : inner(node) + "</" + tag + ">");
}
function inner(node) { return escapeText(node._text) + node.children.map(serialize).join(""); }
Object.defineProperty(Node.prototype, "innerHTML", {
  get: function () { return inner(this); },
  set: function (html) {
    this.textContent = "";
    var stack = [this], token = /<\/?([a-zA-Z][\w-]*)([^>]*)>|([^<]+)/g, m;
    while ((m = token.exec(String(html)))) {
      var top = stack[stack.length - 1];
      if (m[3] !== undefined) { top.appendChild(document.createTextNode(decodeText(m[3]))); continue; }
      if (m[0].charAt(1) === "/") { if (stack.length > 1) stack.pop(); continue; }
      var attrs = {}, a = /([\w-]+)(?:="([^"]*)")?/g, am;
      while ((am = a.exec(m[2]))) attrs[am[1]] = am[2] === undefined ? "" : decodeText(am[2]);
      var tag = m[1].toLowerCase(), el = make(top, tag, attrs);
      if (!VOID[tag] && !/\/\s*$/.test(m[2])) stack.push(el);
    }
  },
});
Node.prototype.focus = function () { document.activeElement = this; };
Node.prototype.scrollIntoView = function () { window.scrolledTo = this; };
var stored = {};
function Storage() { this.items = {}; }
Storage.prototype.getItem = function (k) { return k in this.items ? this.items[k] : null; };
Storage.prototype.setItem = function (k, v) { this.items[k] = String(v); };
window.localStorage = new Storage();
window.sessionStorage = new Storage();
function text(selector) { var n = document.querySelector(selector); return n ? n.textContent : null; }
function all(selector) { return document.querySelectorAll(selector).map(function (n) { return n.textContent; }); }
"""

#: What a lesson card's test plays the learner with, after :data:`PAGE`: timers that can be
#: cancelled (``pass(ms)`` runs what falls due), what the player was asked to play (``played``,
#: ``hear()`` ends every clip), the card on screen, and Omnia (``omnia(replies)``: each op's reply;
#: ``sent`` holds ``[op, data]``, ``tell(message)`` is what it says to the page).
LESSON_PAGE = r"""
var queue = [], timerId = 1;
setTimeout = function (fn, ms) { queue.push({id: timerId, fn: fn, at: clock + (ms || 0)}); return timerId++; };
clearTimeout = function (id) { queue = queue.filter(function (t) { return t.id !== id; }); };
function pass(ms) {
  for (var end = clock + ms; ; ) {
    var due = queue.filter(function (t) { return t.at <= end; })
      .sort(function (a, b) { return a.at - b.at || a.id - b.id; })[0];
    if (!due) break;
    clock = Math.max(clock, due.at);
    clearTimeout(due.id);
    due.fn();
  }
  clock = end;
}
var played = [];
Node.prototype.play = function () { played.push(this.src); return null; };
Node.prototype.pause = function () {};
Node.prototype.load = function () {};
function clips() { return played.filter(function (s) { return s.indexOf("data:") !== 0; }); }
function hear() {
  var p = document.getElementById("dynPlayer");
  for (var i = 0; i < 40 && p.onended; i++) p.onended();
}
pycmd = undefined;
var sent = [];
function omnia(replies) {
  window.omniaCard = {card_id: 77, reps: 0};
  pycmd = function (msg, cb) {
    if (msg === "ans") { sent.push(["ans"]); return; }
    var m = JSON.parse(msg.slice("omnia:".length));
    var reply = (replies || {})[m.op];
    if (m.plugin !== "lesson_walk" && !reply) return;   /* another feature, that is off */
    sent.push([m.op, m.data]);
    if (cb) cb(reply ? reply(m.data) : {ok: true, voice: false, auto: false, marks: []});
  };
}
/* What the page said, but for who has the keyboard ("focus"). */
function ops() { return sent.map(function (s) { return s[0]; }).filter(function (op) { return op !== "focus"; }); }
function tell(message) { window.omniaLesson.take(message); }
function click(selector, n) { fire(document.querySelectorAll(selector)[n || 0], "click"); }
function pick(words) {
  fire(byClass("lc-option").filter(function (b) {
    return b.querySelector("span").textContent === words;
  })[0], "click");
}
/* Type words in the answer box and press Check. */
function write(words) {
  var box = document.querySelector(".lc-field");
  box.value = words;
  fire(box, "input");
  pass(400);
  click(".lc-go");
}
"""


def run_page(*chunks: str) -> list:
    """Run ``chunks`` in node after the fake page (:data:`PAGE`); return what they push on ``out``."""
    node = shutil.which("node")
    if node is None:
        pytest.skip("needs node")
    dom = _DOM.read_text(encoding="utf-8")
    script = "\n".join(
        [dom, PRELUDE, PAGE, *chunks, "console.log(JSON.stringify(out));"]
    )
    done = subprocess.run(
        [node, "-"],
        input=script,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
    )
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


class IeltsSample:
    """One IELTS sample's document: its card templates and the shared blocks they carry."""

    def __init__(self, sample_id: str) -> None:
        self.document = SampleDocument.read(SHIPPED / sample_id / DOCUMENT_FILE)
        note_type = self.document.note_type
        assert note_type is not None
        self.note_type = note_type
        self.templates: dict[str, tuple[str, str]] = {
            t["name"]: (t["front"], t["back"]) for t in note_type["templates"]
        }

    def sides(self) -> dict[str, str]:
        """``{"<template> front": source, "<template> back": source}`` and ``{"css": ...}``."""
        found = {"css": self.note_type["css"]}
        for name, (front, back) in self.templates.items():
            found[f"{name} front"] = front
            found[f"{name} back"] = back
        return found

    def copies(self, name: str) -> dict[str, str]:
        """``{side: block}`` for every side carrying the block ``name``, markers included."""
        pattern = re.compile(
            rf"/\* {re.escape(name)}:begin \*/.*?/\* {re.escape(name)}:end \*/", re.S
        )
        found = {}
        for side, source in self.sides().items():
            blocks = pattern.findall(source)
            assert len(blocks) <= 1, f"{name} twice in {side}"
            if blocks:
                found[side] = blocks[0]
        return found

    def block(self, name: str) -> str:
        """The block ``name``, after checking every copy of it is the same."""
        copies = self.copies(name)
        assert copies, f"no {name} block"
        assert (
            len(set(copies.values())) == 1
        ), f"{name} differs between {sorted(copies)}"
        return next(iter(copies.values()))

    def side(self, template: str, back: bool, fields: Mapping[str, str]) -> str:
        """Statements that render one side with ``fields`` into ``#qa`` and run its scripts."""
        source = self.templates[template][1 if back else 0]
        return PageScript.side(CardTemplate(source).render(fields))

    def makes_card(self, template: str, fields: Mapping[str, str]) -> bool:
        """Whether a note holding ``fields`` gets the card ``template`` (Anki's rule)."""
        return CardTemplate(self.templates[template][0]).makes_card(fields)
