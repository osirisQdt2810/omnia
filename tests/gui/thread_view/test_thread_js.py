"""The shipped reviewer script (``gui/thread_view/web/thread.js``), run in node over a small DOM.

The pattern of ``tests/gui/test_voice_picker_random.py``: just enough of a document for the
library to run, a recording ``pycmd``, and snapshots of what a learner would see. The reply it
draws is built by the real :class:`~omnia.plugins.thread_view.domain.Conversation`, so the script
and the payload are tested together.
"""

from __future__ import annotations

import json
import shutil
import subprocess

import pytest

from omnia.core.reviewer.side import ANSWER, QUESTION
from omnia.plugins.thread_view.domain import Conversation, ThreadButton, ThreadSpec
from omnia.plugins.thread_view.integration import thread_reviewer

_SPEC = ThreadSpec()
_NOTES = [
    _SPEC.read(1, ["thread::a", "thread-step::1", "thread-part::1"], {"Prompt": "Why us?", "Answer": "Because."}),
    _SPEC.read(2, ["thread::a", "thread-step::2", "thread-part::1"], {"Prompt": "A project?", "Answer": "First"}),
    _SPEC.read(3, ["thread::a", "thread-step::2", "thread-part::2"], {"Prompt": "A project?", "Answer": "Then"}),
    _SPEC.read(4, ["thread::a", "thread-step::3", "thread-part::1"], {"Prompt": "Questions?", "Answer": "Yes."}),
]  # fmt: skip

#: Enough of a DOM for thread.js: elements with classes, attributes, text and listeners; a
#: document whose listeners see an event after the target's own (capture ones first).
_DOM = r"""
function Node(tag) {
  this.tagName = tag.toUpperCase(); this.children = []; this.parentNode = null;
  this.className = ""; this.attrs = {}; this.handlers = {}; this.id = "";
  this._text = ""; this.scrollTop = 0; this.offsetTop = 0;
  var self = this;
  this.classList = {
    contains: function (c) { return self.className.split(/\s+/).indexOf(c) >= 0; },
    add: function (c) { if (!this.contains(c)) { self.className = (self.className + " " + c).trim(); } },
    remove: function (c) {
      self.className = self.className.split(/\s+/).filter(function (x) { return x && x !== c; }).join(" ");
    },
    toggle: function (c, force) {
      var on = force === undefined ? !this.contains(c) : !!force;
      if (on) { this.add(c); } else { this.remove(c); }
      return on;
    },
  };
}
Object.defineProperty(Node.prototype, "textContent", {
  get: function () { return this._text + this.children.map(function (c) { return c.textContent; }).join(""); },
  set: function (v) { this.children = []; this._text = String(v); },
});
Object.defineProperty(Node.prototype, "firstChild", { get: function () { return this.children[0] || null; } });
Node.prototype.appendChild = function (c) { c.parentNode = this; this.children.push(c); return c; };
Node.prototype.removeChild = function (c) { this.children.splice(this.children.indexOf(c), 1); c.parentNode = null; return c; };
Node.prototype.insertBefore = function (c, ref) { c.parentNode = this; this.children.splice(this.children.indexOf(ref), 0, c); return c; };
Node.prototype.setAttribute = function (k, v) { this.attrs[k] = String(v); };
Node.prototype.getAttribute = function (k) { return k in this.attrs ? this.attrs[k] : null; };
Node.prototype.addEventListener = function (t, fn) { (this.handlers[t] = this.handlers[t] || []).push(fn); };
Node.prototype.blur = function () {};
Node.prototype.contains = function (o) { for (; o; o = o.parentNode) { if (o === this) { return true; } } return false; };
Node.prototype.all = function () {
  var out = [];
  this.children.forEach(function (c) { out.push(c); out = out.concat(c.all()); });
  return out;
};
Node.prototype.querySelector = function (sel) {
  var cls = sel.slice(1);
  return this.all().find(function (n) { return n.classList.contains(cls); }) || null;
};
var docListeners = [];
function fire(target, type, extra) {
  var stopped = false;
  var ev = Object.assign({ type: type, target: target,
    stopPropagation: function () { stopped = true; }, preventDefault: function () {} }, extra || {});
  docListeners.filter(function (l) { return l.type === type && l.capture; }).forEach(function (l) { l.fn(ev); });
  for (var n = target; n && !stopped; n = n.parentNode) {
    (n.handlers[type] || []).forEach(function (fn) { fn(ev); });
  }
  if (!stopped) {
    docListeners.filter(function (l) { return l.type === type && !l.capture; }).forEach(function (l) { l.fn(ev); });
  }
}
var document = {
  body: new Node("body"), head: new Node("head"),
  createElement: function (t) { return new Node(t); },
  getElementById: function (id) {
    var all = this.head.all().concat(this.body.all());
    return all.find(function (n) { return n.id === id; }) || null;
  },
  addEventListener: function (t, fn, capture) { docListeners.push({ type: t, fn: fn, capture: !!capture }); },
  removeEventListener: function (t, fn, capture) {
    docListeners = docListeners.filter(function (l) { return !(l.type === t && l.fn === fn && l.capture === !!capture); });
  },
};
var window = {};
var calls = [];
function pycmd(msg, cb) { calls.push({ msg: msg, cb: cb }); }
var style = new Node("style"); style.id = "omnia-style-thread_view"; document.head.appendChild(style);

function root() { return document.getElementById("omnia-thread-view"); }
function q(cls) { return root().querySelector("." + cls); }
function hiddenBySpoiler(n) {
  var revealed = false;
  for (var a = n; a; a = a.parentNode) { if (a.classList.contains("omnia-tv--revealed")) { revealed = true; } }
  if (revealed) { return false; }
  for (var b = n; b; b = b.parentNode) { if (b.classList.contains("omnia-tv__spoiler")) { return true; } }
  return false;
}
// The words a learner sees in the panel body, in order.
function seen() {
  return q("omnia-tv__body").all().filter(function (n) {
    return n._text && !hiddenBySpoiler(n);
  }).map(function (n) { return n._text; });
}
function snap(label) {
  var r = root();
  out.push({ label: label, present: !!r, open: !!r && r.classList.contains("omnia-tv--open"),
    corner: r ? r.className.split(" ")[0] : null,
    seen: r ? seen() : [], calls: calls.map(function (c) { return c.msg; }),
    current: r ? r.all().filter(function (n) { return n.classList.contains("omnia-tv__turn--current"); })
      .map(function (n) { return n.getAttribute("aria-current"); }) : [] });
}
var out = [];
"""


def _run(steps: str) -> list[dict]:
    script = "\n".join(
        [_DOM, thread_reviewer._LIB_JS, steps, "console.log(JSON.stringify(out));"]
    )
    done = subprocess.run(
        ["node", "-e", script],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
    )
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def _render(side: str, note_id: int = 2, position: str = "top_left") -> str:
    payload = json.dumps(ThreadButton(note_id, side, position).payload())
    return f"window.omniaThreadView.render({payload});"


def _reply(side: str, current: int = 1, *, show_later: bool = False) -> str:
    """The reply ``ThreadReviewer.on_load`` gives for ``_NOTES[current]``'s card."""
    turns = Conversation.of("a", _NOTES).panel_turns(
        _NOTES[current], side, show_later=show_later
    )
    return json.dumps({"ok": True, "turns": turns})


_CLICK_BUTTON = 'fire(q("omnia-tv__button"), "click");'


@pytest.mark.skipif(shutil.which("node") is None, reason="needs node")
class TestThePanel:
    def test_the_button_loads_nothing_until_clicked(self):
        drawn, opened = _run(
            _render(QUESTION) + 'snap("drawn");' + _CLICK_BUTTON + 'snap("opened");'
        )
        assert (drawn["present"], drawn["open"], drawn["calls"]) == (True, False, [])
        assert drawn["corner"] == "omnia-tv--top_left"
        assert opened["open"] is True
        assert opened["calls"] == ["omnia:thread_view:load:2:question"]
        assert opened["seen"] == ["Loading…"]

    def test_the_question_side_hides_this_answer_and_what_follows(self):
        (shown,) = _run(
            _render(QUESTION)
            + _CLICK_BUTTON
            + f"calls[0].cb({_reply(QUESTION)});"
            + 'snap("shown");'
        )
        assert shown["seen"] == [
            "Turn 1",
            "Interviewer:",
            "Why us?",
            "You:",
            "Because.",
            "Turn 2",
            "Interviewer:",
            "A project?",
            "Show the rest",
        ]
        assert shown["current"] == ["step"]

    def test_show_the_rest_reveals_and_hides_again(self):
        revealed, hidden = _run(
            _render(QUESTION)
            + _CLICK_BUTTON
            + f"calls[0].cb({_reply(QUESTION)});"
            + 'fire(q("omnia-tv__toggle"), "click"); snap("revealed");'
            + 'fire(q("omnia-tv__toggle"), "click"); snap("hidden");'
        )
        assert revealed["seen"][7:] == [
            "A project?",
            "Hide the rest",
            "You:",
            "First",
            "Then",
            "Turn 3",
            "Interviewer:",
            "Questions?",
            "You:",
            "Yes.",
        ]
        assert hidden["seen"][-2:] == ["A project?", "Show the rest"]
        assert revealed["open"] is True  # a click inside never closes the panel

    def test_the_answer_side_shows_this_part_and_puts_the_toggle_after_it(self):
        (shown,) = _run(
            _render(ANSWER)
            + _CLICK_BUTTON
            + f"calls[0].cb({_reply(ANSWER)});"
            + 'snap("shown");'
        )
        assert shown["seen"][-4:] == ["A project?", "You:", "First", "Show the rest"]

    def test_esc_the_close_button_and_a_click_outside_dismiss_it(self):
        esc, closed, outside = _run(
            _render(QUESTION)
            + _CLICK_BUTTON
            + 'fire(document.body, "keydown", {key: "Escape"}); snap("esc");'
            + _CLICK_BUTTON
            + 'fire(q("omnia-tv__close"), "click"); snap("closed");'
            + _CLICK_BUTTON
            + 'fire(document.body, "click"); snap("outside");'
        )
        assert [esc["open"], closed["open"], outside["open"]] == [False, False, False]
        assert [esc["present"], closed["present"], outside["present"]] == [True] * 3

    def test_an_open_panel_reloads_on_the_answer_side_of_the_same_card(self):
        (flipped,) = _run(
            _render(QUESTION) + _CLICK_BUTTON + _render(ANSWER) + 'snap("flipped");'
        )
        assert flipped["open"] is True
        assert flipped["calls"] == [
            "omnia:thread_view:load:2:question",
            "omnia:thread_view:load:2:answer",
        ]

    def test_the_answer_side_with_show_later_on_has_nothing_to_toggle(self):
        (shown,) = _run(
            _render(ANSWER)
            + _CLICK_BUTTON
            + f"calls[0].cb({_reply(ANSWER, show_later=True)});"
            + 'snap("shown");'
        )
        assert "Show the rest" not in shown["seen"]
        assert shown["seen"][-6:] == [
            "Then",
            "Turn 3",
            "Interviewer:",
            "Questions?",
            "You:",
            "Yes.",
        ]

    def test_a_stale_reply_never_folds_away_what_the_learner_opened(self):
        # Opened, closed and opened again before the first reply came back: two loads.
        (state,) = _run(
            _render(QUESTION)
            + _CLICK_BUTTON
            + 'fire(q("omnia-tv__close"), "click");'
            + _CLICK_BUTTON
            + f"calls[1].cb({_reply(QUESTION)});"
            + 'fire(q("omnia-tv__toggle"), "click");'
            + f"calls[0].cb({_reply(QUESTION)});"
            + 'snap("after the stale reply");'
        )
        assert len(state["calls"]) == 2
        assert "Hide the rest" in state["seen"]
        assert "Questions?" in state["seen"]

    def test_the_next_card_closes_it_and_a_late_reply_is_dropped(self):
        (late,) = _run(
            _render(QUESTION)
            + _CLICK_BUTTON
            + _render(QUESTION, note_id=4, position="bottom_right")
            + f"calls[0].cb({_reply(QUESTION)});"
            + 'snap("late");'
        )
        assert late["open"] is False
        assert late["corner"] == "omnia-tv--bottom_right"
        assert late["seen"] == ["Loading…"]  # the old card's conversation never drawn

    def test_an_error_reply_is_shown(self):
        (failed,) = _run(
            _render(QUESTION)
            + _CLICK_BUTTON
            + 'calls[0].cb({ok: false, error: "This note no longer exists."});'
            + 'snap("failed");'
        )
        assert failed["seen"] == ["This note no longer exists."]

    def test_clear_takes_the_button_off_and_render_brings_it_back(self):
        cleared, back = _run(
            _render(QUESTION)
            + "window.omniaThreadView.clear(); snap('cleared');"
            + _render(QUESTION)
            + "snap('back');"
        )
        assert (cleared["present"], back["present"]) == (False, True)

    def test_remove_detaches_listeners_style_and_library(self):
        (state,) = _run(
            _render(QUESTION)
            + "window.omniaThreadView.remove();"
            + "out.push({left: docListeners.length, lib: !!window.omniaThreadView,"
            + " style: !!document.getElementById('omnia-style-thread_view')});"
        )
        assert state == {"left": 0, "lib": False, "style": False}


class TestTheScriptStaysSafe:
    def test_every_string_goes_in_as_text(self):
        # Field text is the learner's own content: never parsed as markup.
        code = "\n".join(
            line
            for line in thread_reviewer._LIB_JS.splitlines()
            if not line.strip().startswith("//")
        )
        assert "innerHTML" not in code
        assert "insertAdjacentHTML" not in code
        assert "textContent" in code


#: A card webview over ``tests/fake_dom.js``: Anki's #qa, whose content a card template fills,
#: here with the Interview Speaking sample's top row and the slot at its end.
_CARD_PAGE = """
var qa = make(document.body, "div", {id: "qa"});
function card(withSlot) {
  qa.children.slice().forEach(function (c) { qa.removeChild(c); });
  var top = make(qa, "div", {class: "iv-top"});
  make(top, "span", {class: "chip"}, "Section");
  if (withSlot) { make(top, "span", {class: "omnia-slot", "data-omnia": "thread_view"}); }
  mutated(qa);
}
function snap(label) {
  var root = document.getElementById("omnia-thread-view");
  var host = root && root.parentNode;
  out.push({label: label, present: !!root,
    where: !root ? null : host === document.body ? "body"
      : host.getAttribute("data-omnia") === "thread_view" ? "slot" : "elsewhere",
    cls: root ? root.className : null, slotLib: !!window.omniaSlot, calls: calls.slice()});
}
"""


def _placed(side: str, position: str = "card_slot", note_id: int = 2) -> str:
    payload = json.dumps(ThreadButton(note_id, side, position).payload())
    return f"window.omniaThreadView.render({payload});"


class TestInTheCardsSlot:
    def _run(self, run_in_page, *steps: str) -> list[dict]:
        return run_in_page(_CARD_PAGE, thread_reviewer._LIB_JS, *steps)

    def test_a_card_with_a_slot_holds_the_button_in_its_top_row(self, run_in_page):
        (state,) = self._run(
            run_in_page, "card(true);", _placed(QUESTION), 'snap("x");'
        )
        assert (state["where"], state["cls"]) == ("slot", "omnia-tv--slot")

    def test_a_card_without_one_gets_it_in_the_top_right_corner(self, run_in_page):
        (state,) = self._run(
            run_in_page, "card(false);", _placed(QUESTION), 'snap("x");'
        )
        assert (state["where"], state["cls"]) == ("body", "omnia-tv--top_right")

    def test_a_chosen_corner_ignores_the_slot(self, run_in_page):
        (state,) = self._run(
            run_in_page, "card(true);", _placed(QUESTION, "bottom_left"), 'snap("x");'
        )
        assert (state["where"], state["cls"]) == ("body", "omnia-tv--bottom_left")

    def test_it_follows_the_card_to_its_answer_side_with_the_panel_open(
        self, run_in_page
    ):
        # Anki may redraw #qa after the show-time script ran: the button must follow.
        (state,) = self._run(
            run_in_page,
            "card(true);",
            _placed(QUESTION),
            'fire(document.getElementById("omnia-thread-view")'
            '.querySelector(".omnia-tv__button"), "click");',
            _placed(ANSWER),
            "card(true);",
            'snap("answer side");',
        )
        assert state["where"] == "slot"
        assert state["cls"] == "omnia-tv--slot omnia-tv--open"
        assert state["calls"][-1] == "omnia:thread_view:load:2:answer"

    def test_a_card_out_of_the_thread_takes_it_away_and_lets_the_slot_go(
        self, run_in_page
    ):
        (state,) = self._run(
            run_in_page,
            "card(true);",
            _placed(QUESTION),
            "card(true);",
            "window.omniaThreadView.clear();",
            'snap("cleared");',
        )
        assert (state["present"], state["slotLib"]) == (False, False)
