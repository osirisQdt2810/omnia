"""Every shipped sample's cards work WITHOUT Omnia: Omnia only adds features.

A learner may share a deck, open it on AnkiDroid or AnkiMobile, or switch Omnia off; the cards
must still show, play and quiz. So each card side is rendered as Anki renders it and run in
node on ``tests/fake_dom.js`` with NO ``pycmd`` (only Anki's desktop reviewer defines it) and
no Omnia script injected (``window.omniaCard`` is never set). Each ``<script>`` runs at global
scope and on its own, as a browser runs it, so one failing script is reported by its number.

Two static rules back the run up, for the paths a test does not click through: every
``pycmd(`` call sits after a ``typeof pycmd`` check in its script.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess

import pytest

from omnia.plugins.samples.sample_library.catalog.document import (
    DOCUMENT_FILE,
    SampleDocument,
)
from tests.conftest import REPO_ROOT
from tests.plugins.samples.sample_library.learning_quiz_page import (
    CardTemplate,
    PageScript,
)

SHIPPED = REPO_ROOT / "docs" / "samples"
_DOM = REPO_ROOT / "tests" / "fake_dom.js"
_SCRIPT = re.compile(
    r"<script\b(?![^>]*application/json)[^>]*>(.*?)</script>", re.S | re.I
)
_COMMENT = re.compile(r"/\*.*?\*/|(?<![:\"'\\])//[^\n]*", re.S)

#: The browser the cards use beyond ``fake_dom.js``: ``window`` as the global object,
#: descendant selectors, ``innerHTML``, tables, storage, audio; timers a test drains; and no
#: ``pycmd``. ``guard`` runs one script and records what it threw.
_PAGE = r"""
Object.assign(globalThis, {innerWidth: 1000, addEventListener: window.addEventListener,
                           removeEventListener: window.removeEventListener});
window = globalThis;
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
Object.defineProperty(Node.prototype, "innerHTML", {
  get: function () { return this.textContent; },
  set: function (html) {
    var self = this;
    this.textContent = "";
    String(html).split(/(<[^>]*>)/).forEach(function (part) {
      var open = /^<([a-z0-9]+)/i.exec(part);
      if (open) { make(self, open[1], {}); } else if (part && part[0] !== "<") { make(self, "#text", {}, part); }
    });
  },
});
Object.defineProperty(Node.prototype, "lastChild", {
  get: function () { return this.children[this.children.length - 1] || null; },
});
Node.prototype.insertRow = function () { return make(this, "tr", {}); };
Node.prototype.insertCell = function () { return make(this, "td", {}); };
Node.prototype.replaceWith = function (other) {
  this.parentNode.insertBefore(other, this);
  this.parentNode.removeChild(this);
};
Node.prototype.play = function () { return null; };
Node.prototype.pause = function () {};
Node.prototype.load = function () {};
var store = {};
var localStorage = {
  getItem: function (k) { return k in store ? store[k] : null; },
  setItem: function (k, v) { store[k] = String(v); },
};
var sessionStorage = localStorage;
var timers = [];
setTimeout = function (fn) { timers.push(fn); return timers.length; };
setInterval = function () { return 0; };
var qa = make(document.body, "div", {id: "qa"});
pycmd = undefined;
var errors = [];
function guard(label, fn) {
  try { fn(); } catch (e) { errors.push(label + ": " + String(e && e.stack || e).split("\n")[0]); }
}
function drain(label) {
  for (var i = 0; i < 50 && timers.length; i++) {
    var due = timers; timers = [];
    due.forEach(function (fn) { guard(label + " timer", fn); });
  }
}
"""

#: What each card shows once its scripts ran: ``{selector: attribute}`` that must be filled
#: on at least one element (an empty attribute name means its text).
_RENDERED = {
    ("ankivocabulary", "word2mean"): {".wlW": "data-w"},
    ("ankivocabulary", "mean2word"): {".wlW": "data-w"},
    ("ankivocabulary", "wordweb"): {".wwBlank": "data-answer", ".wwVi": ""},
}


def _samples() -> list[tuple[str, str]]:
    found = []
    for path in sorted(SHIPPED.glob(f"*/{DOCUMENT_FILE}")):
        note_type = SampleDocument.read(path).note_type
        if note_type is not None:
            found += [(path.parent.name, t["name"]) for t in note_type["templates"]]
    return found


def _note_type(sample_id: str) -> dict:
    note_type = SampleDocument.read(SHIPPED / sample_id / DOCUMENT_FILE).note_type
    assert note_type is not None
    return note_type


def _value(field: str) -> str:
    """A generic value for ``field``: a sound, its file name, a list, or plain text."""
    name = field.lower()
    if "filename" in name:
        return "file.mp3"
    if "audio" in name:
        return "[sound:file.mp3]"
    if name in ("synonyms", "antonyms"):
        return "<ul><li>alpha (ˈælfə) (an pha): first</li><li>beta (ˈbeɪtə) (bê ta)</li></ul>"
    return f"{field} text"


def _side(label: str, rendered: str) -> str:
    """``rendered`` put in ``#qa``, then each script run on its own at global scope."""
    page = PageScript.side(_SCRIPT.sub("", rendered))
    chunks = [f"guard({json.dumps(label + ' html')}, function () {{", page, "});"]
    for index, body in enumerate(_SCRIPT.findall(rendered)):
        chunks.append(
            f"guard({json.dumps(f'{label} script {index}')}, "
            f"function () {{ (0, eval)({json.dumps(body)}); }});"
        )
    chunks.append(f"drain({json.dumps(label)});")
    return "\n".join(chunks)


def _run(sample_id: str, template: str, check: str = "") -> dict:
    node = shutil.which("node")
    if node is None:
        pytest.skip("needs node")
    note_type = _note_type(sample_id)
    fields = {f: _value(f) for f in note_type["fields"]}
    card = next(t for t in note_type["templates"] if t["name"] == template)
    front = CardTemplate(card["front"]).render(fields)
    back = CardTemplate(card["back"]).render({**fields, "FrontSide": front})
    script = "\n".join(
        [
            _DOM.read_text(encoding="utf-8"),
            _PAGE,
            "var sides = {};",
            _side("front", front),
            check.replace("SIDE", "front"),
            _side("back", back),
            check.replace("SIDE", "back"),
            "console.log(JSON.stringify({errors: errors, sides: sides}));",
        ]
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


@pytest.mark.parametrize("sample_id, template", _samples())
class TestEveryCardRunsWithoutOmnia:
    def test_no_script_throws(self, sample_id, template):
        assert _run(sample_id, template)["errors"] == []

    def test_every_play_button_finds_its_file(self, sample_id, template):
        check = """
        sides.SIDE = document.querySelectorAll("#qa *").filter(function (n) {
          return n.hasAttribute("data-file") && !n.getAttribute("data-file");
        }).map(function (n) { return n.tagName + "." + n.className; });
        """
        sides = _run(sample_id, template, check)["sides"]

        assert sides == {"front": [], "back": []}


@pytest.mark.parametrize("sample_id, template", sorted(_RENDERED))
def test_what_the_card_quizzes_on_is_drawn_from_its_own_fields(sample_id, template):
    wanted = _RENDERED[(sample_id, template)]
    check = f"""
    sides.SIDE = {json.dumps(wanted)};
    Object.keys(sides.SIDE).forEach(function (sel) {{
      var attr = sides.SIDE[sel];
      sides.SIDE[sel] = document.querySelectorAll("#qa " + sel).some(function (n) {{
        return attr ? !!n.getAttribute(attr) : !!n.textContent.trim();
      }});
    }});
    """
    sides = _run(sample_id, template, check)["sides"]

    side = "front" if template == "wordweb" else "back"
    assert all(sides[side].values()), sides[side]


class TestPycmdIsAlwaysChecked:
    @pytest.mark.parametrize("sample_id, template", _samples())
    def test_every_call_follows_a_typeof_check_in_its_script(self, sample_id, template):
        card = next(
            t for t in _note_type(sample_id)["templates"] if t["name"] == template
        )
        unguarded = []
        for side in ("front", "back"):
            for index, body in enumerate(_SCRIPT.findall(card[side])):
                code = _COMMENT.sub("", body)
                for call in re.finditer(r"(?<![\w.])pycmd\s*\(", code):
                    if "typeof pycmd" not in code[: call.start()]:
                        unguarded.append(f"{side} script {index} at {call.start()}")

        assert unguarded == []

    def test_the_type_answer_box_is_on_the_typing_card(self):
        mean2word = next(
            t
            for t in _note_type("ankivocabulary")["templates"]
            if t["name"] == "mean2word"
        )
        assert "{{type:Word}}" in mean2word["front"]
